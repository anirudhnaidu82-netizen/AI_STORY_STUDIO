"""Krita dock widget for importing, explicitly approving, and exporting artwork."""

from __future__ import annotations

import os
import re
import tempfile
from pathlib import Path

from krita import DockWidget, DockWidgetFactory, DockWidgetFactoryBase, Krita

try:
    from PyQt6.QtCore import QByteArray, QSettings, Qt
    from PyQt6.QtGui import QImage
    from PyQt6.QtWidgets import (
        QAbstractItemView,
        QFileDialog,
        QHBoxLayout,
        QLabel,
        QListWidget,
        QListWidgetItem,
        QMessageBox,
        QPushButton,
        QTreeWidget,
        QTreeWidgetItem,
        QVBoxLayout,
        QWidget,
    )
except ImportError:
    from PyQt5.QtCore import QByteArray, QSettings, Qt
    from PyQt5.QtGui import QImage
    from PyQt5.QtWidgets import (
        QAbstractItemView,
        QFileDialog,
        QHBoxLayout,
        QLabel,
        QListWidget,
        QListWidgetItem,
        QMessageBox,
        QPushButton,
        QTreeWidget,
        QTreeWidgetItem,
        QVBoxLayout,
        QWidget,
    )

from .asset_workflow import (
    EXPORTS_RELATIVE_PATH,
    WORKING_ASSETS_RELATIVE_PATH,
    WorkflowError,
    approve_asset,
    atomic_commit_file,
    find_asset,
    import_offset,
    load_manifest,
    mark_exported,
    mark_imported,
    mark_validated,
    resolve_export_target,
    resolve_project_paths,
    resolve_reconstruction_asset,
    resolve_working_asset,
    save_manifest,
    validate_png,
)
from .candidate_export import (
    CandidateLayer,
    export_traced_candidates,
    resolve_candidate_asset,
)


DOCKER_TITLE = "AI STORY STUDIO"
LAYER_PREFIX = "AI_STORY_STUDIO_ASSET:"
REFERENCE_GROUP_NAME = "REFERENCE ONLY — extracted source views (non-production)"
PNG_FORMAT = QImage.Format_ARGB32 if hasattr(QImage, "Format_ARGB32") else QImage.Format.Format_ARGB32
USER_ROLE = Qt.UserRole if hasattr(Qt, "UserRole") else Qt.ItemDataRole.UserRole
MULTI_SELECTION = (
    QAbstractItemView.MultiSelection
    if hasattr(QAbstractItemView, "MultiSelection")
    else QAbstractItemView.SelectionMode.MultiSelection
)
YES_BUTTON = QMessageBox.Yes if hasattr(QMessageBox, "Yes") else QMessageBox.StandardButton.Yes
NO_BUTTON = QMessageBox.No if hasattr(QMessageBox, "No") else QMessageBox.StandardButton.No
ITEM_ENABLED = Qt.ItemIsEnabled if hasattr(Qt, "ItemIsEnabled") else Qt.ItemFlag.ItemIsEnabled


def _asset_id_from_layer_name(name: str) -> str | None:
    match = re.match(r"^" + re.escape(LAYER_PREFIX) + r"([a-z0-9][a-z0-9_-]*)\s*\|", name)
    return match.group(1) if match else None


def _image_bytes(image: QImage) -> bytes:
    bits = image.constBits()
    size = image.sizeInBytes() if hasattr(image, "sizeInBytes") else image.byteCount()
    if hasattr(bits, "asstring"):
        return bytes(bits.asstring(size))
    return bytes(bits[:size])


def _children(node):
    for child in node.childNodes():
        yield child


class AIStoryStudioDocker(DockWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(DOCKER_TITLE)
        self.krita = Krita.instance()
        self.document = None
        self.paths = None
        self.assets_by_filename = {}
        self._build_ui()
        self._load_configured_root()
        self.refresh_document()

    def _build_ui(self):
        container = QWidget(self)
        layout = QVBoxLayout(container)
        layout.addWidget(QLabel("Project folder"))

        root_row = QHBoxLayout()
        self.root_input = QPushButton("Choose project folder…")
        self.root_label = QLabel("No project folder selected")
        self.root_label.setWordWrap(True)
        self.root_input.clicked.connect(self.choose_project_root)
        root_row.addWidget(self.root_input)
        root_row.addWidget(self.root_label, 1)
        layout.addLayout(root_row)

        self.connection_label = QLabel("No Krita document connected")
        self.connection_label.setWordWrap(True)
        layout.addWidget(self.connection_label)
        layout.addWidget(QLabel("Character: Richard Hayes"))

        self.connect_button = QPushButton("Connect / refresh document")
        self.connect_button.clicked.connect(self.refresh_document)
        layout.addWidget(self.connect_button)

        layout.addWidget(QLabel("Document layer hierarchy"))
        self.layer_tree = QTreeWidget()
        self.layer_tree.setHeaderLabels(["Layer", "Type / state"])
        layout.addWidget(self.layer_tree, 1)

        layout.addWidget(QLabel("Working PNG assets (puppet/source_layers)"))
        self.asset_list = QListWidget()
        self.asset_list.setSelectionMode(MULTI_SELECTION)
        layout.addWidget(self.asset_list, 1)

        asset_buttons = QHBoxLayout()
        self.refresh_assets_button = QPushButton("Refresh assets")
        self.import_button = QPushButton("Import selected PNGs")
        self.import_references_button = QPushButton("Import all extracted references")
        self.refresh_assets_button.clicked.connect(self.refresh_assets)
        self.import_button.clicked.connect(self.import_selected_assets)
        self.import_references_button.clicked.connect(self.import_all_extracted_references)
        asset_buttons.addWidget(self.refresh_assets_button)
        asset_buttons.addWidget(self.import_button)
        layout.addLayout(asset_buttons)
        layout.addWidget(self.import_references_button)

        self.approve_button = QPushButton("Approve selected layer(s)…")
        self.approve_button.clicked.connect(self.approve_selected_layers)
        layout.addWidget(self.approve_button)

        self.export_button = QPushButton("Export approved selected layer(s)")
        self.export_button.clicked.connect(self.export_selected_layers)
        layout.addWidget(self.export_button)

        self.export_candidates_button = QPushButton("Export traced candidates (non-production)")
        self.export_candidates_button.clicked.connect(self.export_traced_candidates)
        layout.addWidget(self.export_candidates_button)

        self.import_reconstruction_button = QPushButton("Import provisional reconstruction layers")
        self.import_reconstruction_button.clicked.connect(self.import_reconstruction_layers)
        layout.addWidget(self.import_reconstruction_button)

        self.status_label = QLabel("Choose the AI STORY STUDIO project folder to begin.")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)
        self.setWidget(container)

    def _load_configured_root(self):
        settings = QSettings("AIStoryStudio", "KritaBridge")
        configured = settings.value("project_root", "", type=str)
        if not configured:
            configured = self._discover_root_from_document()
        if configured:
            self._set_project_root(configured, persist=False)

    def _discover_root_from_document(self):
        document = self.krita.activeDocument()
        if document is None or not document.fileName():
            return ""
        current = Path(document.fileName()).resolve().parent
        for candidate in (current, *current.parents):
            if (candidate / "episodes" / "ep01" / "episode.json").is_file():
                return str(candidate)
        return ""

    def choose_project_root(self, *_):
        selected = QFileDialog.getExistingDirectory(self, "Select AI STORY STUDIO project folder")
        if selected:
            self._set_project_root(selected, persist=True)

    def _set_project_root(self, value: str, persist: bool):
        try:
            paths = resolve_project_paths(value)
        except WorkflowError as exc:
            self.paths = None
            self.root_label.setText("Invalid project folder")
            self._show_error(str(exc))
            return
        self.paths = paths
        self.root_label.setText(str(paths.root))
        if persist:
            QSettings("AIStoryStudio", "KritaBridge").setValue("project_root", str(paths.root))
        self.refresh_assets()
        self.status_label.setText(
            "Connected project: "
            + paths.root.name
            + " | Working assets: "
            + str(paths.root / WORKING_ASSETS_RELATIVE_PATH)
        )

    def refresh_document(self, *_):
        self.document = self.krita.activeDocument()
        self.layer_tree.clear()
        if self.document is None:
            self.connection_label.setText("No open Krita document")
            self.status_label.setText("Open a document in Krita, then connect it here.")
            return
        name = self.document.name() or Path(self.document.fileName()).name or "Untitled"
        self.connection_label.setText(
            f"Connected document: {name} ({self.document.width()} × {self.document.height()} px)"
        )
        self._append_layer_children(self.layer_tree.invisibleRootItem(), self.document.rootNode())
        self.layer_tree.expandToDepth(1)

    def _append_layer_children(self, parent_item, parent_node):
        for node in _children(parent_node):
            flags = []
            if not node.visible():
                flags.append("hidden")
            if node.locked():
                flags.append("locked")
            state = node.type()
            if flags:
                state += " (" + ", ".join(flags) + ")"
            item = QTreeWidgetItem([node.name(), state])
            parent_item.addChild(item)
            self._append_layer_children(item, node)

    def refresh_assets(self, *_):
        self.asset_list.clear()
        self.assets_by_filename.clear()
        if self.paths is None:
            self.status_label.setText("Choose a valid AI STORY STUDIO project folder first.")
            return
        try:
            manifest = load_manifest(self.paths)
            manifest_assets = {asset["id"]: asset for asset in manifest["assets"]}
            candidates = sorted(self.paths.source_layers.glob("*.png"), key=lambda item: item.name.lower())
            for candidate in candidates:
                if candidate.is_symlink() or not candidate.is_file():
                    item = QListWidgetItem(f"{candidate.name} — blocked: not a regular working file")
                    item.setFlags(ITEM_ENABLED)
                    self.asset_list.addItem(item)
                    continue
                asset = manifest_assets.get(candidate.stem)
                status = (
                    f"{asset['status']} / approval: {asset['approval_status']}"
                    if asset
                    else "not listed in asset_manifest.json"
                )
                if asset and asset.get("asset_role") == "reference_only":
                    status = f"REFERENCE ONLY — {status}"
                item = QListWidgetItem(f"{candidate.name} — {status}")
                item.setData(USER_ROLE, candidate.name)
                self.asset_list.addItem(item)
                self.assets_by_filename[candidate.name] = asset
            if not candidates:
                self.status_label.setText(
                    "No working PNGs found. Planned components are listed in the asset manifest; "
                    "place reviewed working PNGs in puppet/source_layers."
                )
            else:
                self.status_label.setText(
                    f"Found {len(candidates)} working PNG(s). Imports remain unapproved until you approve them."
                )
        except (WorkflowError, OSError, RuntimeError) as exc:
            self._show_error(str(exc))

    def import_all_extracted_references(self, *_):
        if self.paths is None or self.document is None:
            self._show_error("Choose a project folder and connect an open Krita document first.")
            return
        selected_ids = {
            asset_id
            for asset_id in (
                _asset_id_from_layer_name(node.name())
                for node in self._walk_nodes(self.document.rootNode())
            )
            if asset_id
        }
        self.asset_list.clearSelection()
        selected_items = []
        for index in range(self.asset_list.count()):
            item = self.asset_list.item(index)
            filename = item.data(USER_ROLE)
            asset = self.assets_by_filename.get(filename)
            if (
                asset
                and asset.get("asset_role") == "reference_only"
                and asset["id"] not in selected_ids
            ):
                item.setSelected(True)
                selected_items.append(item)
        if not selected_items:
            self.status_label.setText("No unimported extracted reference cutouts are available.")
            return
        self.import_selected_assets()

    def import_selected_assets(self, *_):
        if self.paths is None or self.document is None:
            self._show_error("Choose a project folder and connect an open Krita document first.")
            return
        selected = self.asset_list.selectedItems()
        if not selected:
            self._show_error("Select one or more listed working PNGs to import.")
            return
        try:
            manifest = load_manifest(self.paths)
            if self.document.colorModel() != "RGBA" or self.document.colorDepth() != "U8":
                raise WorkflowError("Import currently requires an RGBA 8-bit Krita document.")
            prepared = []
            for item in selected:
                filename = item.data(USER_ROLE)
                asset = self.assets_by_filename.get(filename)
                if asset is None:
                    raise WorkflowError(f"{filename} is not registered in the Richard asset manifest.")
                source = resolve_working_asset(self.paths, filename)
                png = validate_png(source)
                asset_id = source.stem
                existing = self._find_asset_layer(asset_id)
                if existing:
                    raise WorkflowError(
                        f"A layer for {asset_id} is already in this document; refresh or remove it before importing again."
                    )
                if asset["approval_status"] == "approved" or asset["status"] in {"approved", "exported", "validated"}:
                    raise WorkflowError(f"{asset_id} is already approved/exported and cannot be re-imported.")
                image = QImage(str(source))
                if image.isNull():
                    raise WorkflowError(f"Krita could not decode {filename}.")
                image = image.convertToFormat(PNG_FORMAT)
                if image.width() != png.width or image.height() != png.height:
                    raise WorkflowError(f"Decoded dimensions changed while reading {filename}.")
                offset_x, offset_y = import_offset(
                    png.width,
                    png.height,
                    self.document.width(),
                    self.document.height(),
                    asset.get("canvas_offset")
                    if asset.get("asset_role") == "reference_only"
                    else None,
                )
                pixel_data = _image_bytes(image)
                if len(pixel_data) != png.width * png.height * 4:
                    raise WorkflowError(f"Krita returned incomplete pixel data for {filename}.")
                prepared.append((filename, source, asset, png, pixel_data, offset_x, offset_y))

            imported = []
            for filename, source, asset, png, pixel_data, offset_x, offset_y in prepared:
                asset_id = source.stem
                node = self.document.createNode(
                    f"{LAYER_PREFIX}{asset_id} | {asset['component']}",
                    "paintlayer",
                )
                if node is None:
                    raise WorkflowError(f"Krita could not create a paint layer for {filename}.")
                set_result = node.setPixelData(
                    QByteArray(pixel_data), offset_x, offset_y, png.width, png.height
                )
                if set_result is False:
                    raise WorkflowError(f"Krita could not write pixel data for {filename}.")
                if len(node.pixelData(offset_x, offset_y, png.width, png.height)) != len(pixel_data):
                    raise WorkflowError(f"Krita did not retain the imported pixels for {filename}.")
                root = (
                    self._reference_group()
                    if asset.get("asset_role") == "reference_only"
                    else self.document.rootNode()
                )
                children = root.childNodes()
                above = children[0] if children else None
                root.addChildNode(node, above)
                if not any(child.name() == node.name() for child in root.childNodes()):
                    raise WorkflowError(f"Krita could not add the layer for {filename} to the document.")
                self.document.setActiveNode(node)
                document_name = self._project_relative_document_name()
                mark_imported(
                    manifest,
                    asset_id,
                    str(source.relative_to(self.paths.root)).replace(os.sep, "/"),
                    document_name,
                    png,
                )
                imported.append(filename)
                save_manifest(self.paths, manifest)
            self.refresh_document()
            self.refresh_assets()
            self.status_label.setText(
                f"Imported {len(imported)} PNG(s) as editable layers. None were approved."
            )
        except (WorkflowError, OSError, ValueError, RuntimeError) as exc:
            self.refresh_document()
            self.refresh_assets()
            self._show_error(str(exc))

    def approve_selected_layers(self, *_):
        if self.paths is None:
            self._show_error("Choose a valid project folder first.")
            return
        nodes = self._selected_nodes()
        asset_ids = [_asset_id_from_layer_name(node.name()) for node in nodes]
        if not nodes or any(asset_id is None for asset_id in asset_ids):
            self._show_error("Select imported AI STORY STUDIO artwork layer(s) in Krita's Layers docker.")
            return
        try:
            manifest = load_manifest(self.paths)
            components = [find_asset(manifest, asset_id)["component"] for asset_id in asset_ids]
            answer = QMessageBox.question(
                self,
                "Approve artwork",
                "I have visually reviewed these layer(s) in Krita and approve them for export:\n\n"
                + "\n".join(f"• {component}" for component in components)
                + "\n\nApproval is recorded in the project manifest.",
                YES_BUTTON | NO_BUTTON,
                NO_BUTTON,
            )
            if answer != YES_BUTTON:
                self.status_label.setText("Approval cancelled; no manifest status changed.")
                return
            for asset_id in asset_ids:
                approve_asset(manifest, asset_id)
            save_manifest(self.paths, manifest)
            self.refresh_assets()
            self.status_label.setText(f"Explicitly approved {len(asset_ids)} layer(s).")
        except (WorkflowError, OSError, ValueError, RuntimeError) as exc:
            self._show_error(str(exc))

    def export_selected_layers(self, *_):
        if self.paths is None or self.document is None:
            self._show_error("Choose a project folder and connect an open Krita document first.")
            return
        nodes = self._selected_nodes()
        if not nodes:
            self._show_error("Select one or more approved paint layers in Krita's Layers docker.")
            return
        temporary_files = []
        try:
            manifest = load_manifest(self.paths)
            records = []
            for node in nodes:
                asset_id = _asset_id_from_layer_name(node.name())
                if asset_id is None:
                    raise WorkflowError(f"Selected layer is not an imported AI STORY STUDIO asset: {node.name()}")
                asset = find_asset(manifest, asset_id)
                if asset["approval_status"] != "approved":
                    raise WorkflowError(f"{asset_id} is not explicitly approved; approve it before export.")
                if node.type() != "paintlayer":
                    raise WorkflowError(f"{asset_id} is not a paint layer and cannot be exported safely.")
                if self.document.colorModel() != "RGBA" or self.document.colorDepth() != "U8":
                    raise WorkflowError("Export currently requires an RGBA 8-bit Krita document.")
                width, height = self.document.width(), self.document.height()
                pixels = node.pixelData(0, 0, width, height)
                if pixels is None or len(pixels) != width * height * 4:
                    raise WorkflowError(f"Krita returned unexpected RGBA pixel data for {asset_id}.")
                image = QImage(pixels, width, height, width * 4, PNG_FORMAT).copy()
                if image.isNull():
                    raise WorkflowError(f"Krita could not convert the selected layer {asset_id} to PNG.")
                target = resolve_export_target(self.paths, asset_id)
                overwrite = False
                if target.exists():
                    answer = QMessageBox.question(
                        self,
                        "Replace existing export?",
                        f"{target.name} already exists. Replace this file?\n"
                        "This explicit confirmation is required; Cancel keeps the existing asset unchanged.",
                        YES_BUTTON | NO_BUTTON,
                        NO_BUTTON,
                    )
                    if answer != YES_BUTTON:
                        raise WorkflowError(f"Export cancelled; existing file was preserved: {target.name}")
                    overwrite = True
                descriptor, temp_name = tempfile.mkstemp(
                    prefix=f".{asset_id}.", suffix=".tmp.png", dir=str(target.parent)
                )
                os.close(descriptor)
                temp_path = Path(temp_name)
                temporary_files.append(temp_path)
                if not image.save(str(temp_path), "PNG"):
                    raise WorkflowError(f"Krita could not save the PNG export for {asset_id}.")
                png = validate_png(temp_path)
                records.append((asset_id, target, temp_path, png, overwrite))

            for asset_id, target, temp_path, png, overwrite in records:
                atomic_commit_file(temp_path, target, overwrite=overwrite)
                relative = str(target.relative_to(self.paths.root)).replace(os.sep, "/")
                mark_exported(manifest, asset_id, relative, png)
                save_manifest(self.paths, manifest)
                final_png = validate_png(target)
                if final_png.sha256 != png.sha256:
                    raise WorkflowError(f"Final export changed during validation: {target.name}")
                mark_validated(manifest, asset_id, final_png)
                save_manifest(self.paths, manifest)
            self.refresh_assets()
            self.status_label.setText(
                f"Exported and validated {len(records)} approved transparent PNG(s) to "
                f"{self.paths.root / EXPORTS_RELATIVE_PATH}."
            )
        except (WorkflowError, OSError, ValueError, RuntimeError) as exc:
            self._show_error(str(exc))
        finally:
            for temp_path in temporary_files:
                if temp_path.exists():
                    temp_path.unlink()

    def export_traced_candidates(self, *_):
        if self.paths is None or self.document is None:
            self._show_error("Choose a project folder and connect an open Krita document first.")
            return
        try:
            if self.document.colorModel() != "RGBA" or self.document.colorDepth() != "U8":
                raise WorkflowError("Candidate export requires an RGBA 8-bit Krita document.")
            manifest = load_manifest(self.paths)
            width, height = self.document.width(), self.document.height()
            layers = []
            for node in self._walk_nodes(self.document.rootNode()):
                if node.type() != "paintlayer":
                    continue
                try:
                    asset = resolve_candidate_asset(node.name(), manifest)
                except WorkflowError:
                    asset = None
                pixel_data = b""
                if asset is not None:
                    pixel_buffer = node.pixelData(0, 0, width, height)
                    if pixel_buffer is None:
                        raise WorkflowError(f"Krita returned no pixel data for {node.name()}.")
                    try:
                        pixel_data = bytes(pixel_buffer)
                    except TypeError as exc:
                        raise WorkflowError(
                            f"Krita returned an unreadable pixel buffer for {node.name()}."
                        ) from exc
                layers.append(CandidateLayer(node.name(), node.type(), pixel_data))

            source_document = (
                self._project_relative_document_name()
                or Path(self.document.fileName()).name
                or "Unsaved Krita document"
            )
            result = export_traced_candidates(
                self.paths,
                manifest,
                layers,
                width,
                height,
                source_document,
            )
            self.status_label.setText(
                f"Created {len(result.exported_asset_ids)} non-production candidate PNG(s); "
                f"{len(result.skipped_layers)} layer(s) skipped. No approval or production status changed. "
                f"Report: {result.report_path}"
            )
        except (WorkflowError, OSError, ValueError, RuntimeError) as exc:
            self._show_error(str(exc))

    def import_reconstruction_layers(self, *_):
        if self.paths is None or self.document is None:
            self._show_error("Choose a project folder and connect an open Krita document first.")
            return
        try:
            if self.document.colorModel() != "RGBA" or self.document.colorDepth() != "U8":
                raise WorkflowError("Reconstruction import requires an RGBA 8-bit Krita document.")
            manifest = load_manifest(self.paths)
            existing_ids = {
                asset_id
                for asset_id in (
                    _asset_id_from_layer_name(node.name())
                    for node in self._walk_nodes(self.document.rootNode())
                )
                if asset_id
            }
            group_name = "PROVISIONAL RECONSTRUCTION — NOT APPROVED"
            group = next(
                (
                    node
                    for node in self.document.rootNode().childNodes()
                    if node.name() == group_name
                ),
                None,
            )
            group_was_created = group is None
            if group is None:
                group = self.document.createNode(group_name, "grouplayer")
                if group is None:
                    raise WorkflowError("Krita could not create the provisional reconstruction group.")

            prepared = []
            for asset in manifest["assets"]:
                asset_id = asset["id"]
                if (
                    asset.get("provenance_status") != "provisional_visible_source_segmentation"
                    or asset.get("asset_role") == "reference_only"
                    or asset_id in existing_ids
                ):
                    continue
                source = resolve_reconstruction_asset(
                    self.paths,
                    asset_id,
                    asset.get("source_file"),
                )
                png = validate_png(source)
                if (png.width, png.height) != (self.document.width(), self.document.height()):
                    raise WorkflowError(
                        f"{asset_id} canvas size does not match the active document; no scaling is allowed."
                    )
                image = QImage(str(source))
                if image.isNull():
                    raise WorkflowError(f"Krita could not decode reconstruction PNG: {source.name}")
                image = image.convertToFormat(PNG_FORMAT)
                pixel_data = _image_bytes(image)
                if len(pixel_data) != png.width * png.height * 4:
                    raise WorkflowError(f"Krita returned incomplete pixel data for {asset_id}.")
                mark_imported(
                    manifest,
                    asset_id,
                    str(source.relative_to(self.paths.root)).replace(os.sep, "/"),
                    self._project_relative_document_name(),
                    png,
                )
                prepared.append((asset, asset_id, png, pixel_data))

            if group_was_created:
                children = self.document.rootNode().childNodes()
                above = children[0] if children else None
                self.document.rootNode().addChildNode(group, above)
                if not any(node.name() == group_name for node in self.document.rootNode().childNodes()):
                    raise WorkflowError("Krita did not add the provisional reconstruction group.")

            imported = []
            for asset, asset_id, png, pixel_data in prepared:
                node = self.document.createNode(
                    f"{LAYER_PREFIX}{asset_id} | {asset['component']}",
                    "paintlayer",
                )
                if node is None:
                    raise WorkflowError(f"Krita could not create a layer for {asset_id}.")
                set_result = node.setPixelData(
                    QByteArray(pixel_data), 0, 0, png.width, png.height
                )
                if set_result is False:
                    raise WorkflowError(f"Krita could not write layer pixels for {asset_id}.")
                group.addChildNode(node, None)
                if not any(child.name() == node.name() for child in group.childNodes()):
                    raise WorkflowError(f"Krita did not retain the imported layer for {asset_id}.")
                imported.append(asset_id)
                existing_ids.add(asset_id)
            if prepared:
                save_manifest(self.paths, manifest)
            self.refresh_document()
            self.status_label.setText(
                f"Imported {len(imported)} provisional layers into an explicitly labeled group. "
                "The saved document was not written; all assets remain unapproved."
            )
        except (WorkflowError, OSError, ValueError, RuntimeError) as exc:
            self.refresh_document()
            self._show_error(str(exc))

    def _selected_nodes(self):
        window = self.krita.activeWindow()
        view = window.activeView() if window is not None else None
        return list(view.selectedNodes()) if view is not None else []

    def _find_asset_layer(self, asset_id):
        for node in self._walk_nodes(self.document.rootNode()):
            if _asset_id_from_layer_name(node.name()) == asset_id:
                return node
        return None

    def _reference_group(self):
        root = self.document.rootNode()
        for node in root.childNodes():
            if node.name() == REFERENCE_GROUP_NAME:
                return node
        group = self.document.createNode(REFERENCE_GROUP_NAME, "grouplayer")
        if group is None:
            raise WorkflowError("Krita could not create the reference-only layer group.")
        root.addChildNode(group, None)
        group.setVisible(False)
        if not any(node.name() == REFERENCE_GROUP_NAME for node in root.childNodes()):
            raise WorkflowError("Krita could not add the reference-only layer group.")
        return group

    def _walk_nodes(self, parent):
        for child in _children(parent):
            yield child
            yield from self._walk_nodes(child)

    def _project_relative_document_name(self):
        if self.document is None or not self.document.fileName() or self.paths is None:
            return None
        document_path = Path(self.document.fileName()).resolve()
        if document_path.is_relative_to(self.paths.root):
            return str(document_path.relative_to(self.paths.root)).replace(os.sep, "/")
        return None

    def _show_error(self, message):
        self.status_label.setText(f"Error: {message}")
        QMessageBox.warning(self, DOCKER_TITLE, message)

    def canvasChanged(self, canvas):
        self.refresh_document()


def register_plugin():
    Krita.instance().addDockWidgetFactory(
        DockWidgetFactory(
            "ai_story_studio_docker",
            DockWidgetFactoryBase.DockRight,
            AIStoryStudioDocker,
        )
    )
