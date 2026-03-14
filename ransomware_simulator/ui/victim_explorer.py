from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QFileInfo, Qt
from PySide6.QtGui import QColor, QBrush
from PySide6.QtWidgets import QFileIconProvider, QSplitter, QTreeWidget, QTreeWidgetItem, QWidget


class VictimExplorerWidget(QWidget):
    """Simple Windows Explorer-like view of demo victim files and lock states."""

    def __init__(self, demo_dir: Path) -> None:
        super().__init__()
        self.demo_dir = demo_dir.resolve()
        self._folder_map: dict[str, Path] = {}

        self.splitter = QSplitter(Qt.Orientation.Horizontal, self)

        self.nav_tree = QTreeWidget(self.splitter)
        self.nav_tree.setColumnCount(1)
        self.nav_tree.setHeaderLabels(["Folders"])
        self.nav_tree.setAlternatingRowColors(True)
        self.nav_tree.itemSelectionChanged.connect(self._on_nav_selection_changed)

        self.detail_tree = QTreeWidget(self.splitter)
        self.detail_tree.setColumnCount(4)
        self.detail_tree.setHeaderLabels(["Name", "Type", "Status", "Path"])
        self.detail_tree.setAlternatingRowColors(True)

        self._icon_provider = QFileIconProvider()
        style = self.style()
        self._locked_icon = style.standardIcon(style.StandardPixmap.SP_MessageBoxCritical)
        self._ok_icon = style.standardIcon(style.StandardPixmap.SP_DialogApplyButton)
        self._folder_icon = style.standardIcon(style.StandardPixmap.SP_DirIcon)

        self.splitter.setStyleSheet(
            "QTreeWidget {background: #0d1424; color: #dce6f2; border: 1px solid #1e2f4a;}"
            "QHeaderView::section {background: #13213a; color: #9ccfd8; padding: 4px; border: 0;}"
        )

        self.splitter.setSizes([280, 720])
        self.splitter.resize(self.size())

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        self.splitter.setGeometry(self.rect())

    def refresh(self) -> None:
        if not self.demo_dir.exists():
            return

        self._build_navigation_tree()
        self._refresh_detail_for_selected_folder()

    def _build_navigation_tree(self) -> None:
        selected_path = self._selected_folder_path()
        self._folder_map.clear()
        self.nav_tree.clear()

        root = QTreeWidgetItem([self.demo_dir.name])
        root.setIcon(0, self._folder_icon)
        root_key = str(self.demo_dir)
        root.setData(0, Qt.ItemDataRole.UserRole, root_key)
        self._folder_map[root_key] = self.demo_dir
        self.nav_tree.addTopLevelItem(root)

        folder_nodes: dict[Path, QTreeWidgetItem] = {self.demo_dir: root}
        folders = [p for p in self.demo_dir.rglob("*") if p.is_dir()]
        for folder in sorted(folders, key=lambda p: str(p.relative_to(self.demo_dir)).lower()):
            parent_path = folder.parent
            parent_node = folder_nodes.get(parent_path, root)
            node = QTreeWidgetItem([folder.name])
            node.setIcon(0, self._folder_icon)
            key = str(folder)
            node.setData(0, Qt.ItemDataRole.UserRole, key)
            self._folder_map[key] = folder
            parent_node.addChild(node)
            folder_nodes[folder] = node

        self.nav_tree.expandToDepth(1)
        self.nav_tree.resizeColumnToContents(0)

        restored = self._select_folder_path(selected_path)
        if not restored:
            self.nav_tree.setCurrentItem(root)

    def _selected_folder_path(self) -> Path:
        item = self.nav_tree.currentItem()
        if item is None:
            return self.demo_dir

        key = item.data(0, Qt.ItemDataRole.UserRole)
        if isinstance(key, str) and key in self._folder_map:
            return self._folder_map[key]
        return self.demo_dir

    def _select_folder_path(self, path: Path) -> bool:
        target = str(path.resolve())
        for i in range(self.nav_tree.topLevelItemCount()):
            root = self.nav_tree.topLevelItem(i)
            if self._select_in_subtree(root, target):
                return True
        return False

    def _select_in_subtree(self, item: QTreeWidgetItem, target_key: str) -> bool:
        key = item.data(0, Qt.ItemDataRole.UserRole)
        if key == target_key:
            self.nav_tree.setCurrentItem(item)
            return True
        for i in range(item.childCount()):
            if self._select_in_subtree(item.child(i), target_key):
                return True
        return False

    def _on_nav_selection_changed(self) -> None:
        self._refresh_detail_for_selected_folder()

    def _refresh_detail_for_selected_folder(self) -> None:
        folder = self._selected_folder_path()
        self.detail_tree.clear()

        entries = sorted(folder.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
        for entry in entries:
            self._add_detail_item(entry)

        self.detail_tree.resizeColumnToContents(0)
        self.detail_tree.resizeColumnToContents(1)
        self.detail_tree.resizeColumnToContents(2)
        self.detail_tree.resizeColumnToContents(3)

    def _add_detail_item(self, entry: Path) -> None:
        if entry.is_dir():
            row = QTreeWidgetItem([entry.name, "Folder", "Open", str(entry.relative_to(self.demo_dir))])
            row.setIcon(0, self._folder_icon)
            row.setIcon(2, self._ok_icon)
            row.setForeground(2, QBrush(QColor("#9ee6a0")))
            self.detail_tree.addTopLevelItem(row)
            return

        ext = entry.suffix.lower() if entry.suffix else "file"
        status = "Locked" if entry.name.endswith(".locked") else "Unlocked"
        row = QTreeWidgetItem([entry.name, ext, status, str(entry.relative_to(self.demo_dir))])
        row.setIcon(0, self._icon_provider.icon(QFileInfo(str(entry))))
        row.setIcon(2, self._locked_icon if status == "Locked" else self._ok_icon)
        row.setForeground(1, QBrush(self._type_color(ext)))
        row.setForeground(2, QBrush(QColor("#ff7a7a") if status == "Locked" else QColor("#9ee6a0")))
        self.detail_tree.addTopLevelItem(row)

    def _type_color(self, ext: str) -> QColor:
        if ext in {".docx", ".txt"}:
            return QColor("#8dc3ff")
        if ext in {".xlsx", ".csv"}:
            return QColor("#8ff0a4")
        if ext in {".jpg", ".png"}:
            return QColor("#ffd580")
        if ext == ".pdf":
            return QColor("#ff9f9f")
        if ext == ".locked":
            return QColor("#ff7a7a")
        return QColor("#cfd8e3")
