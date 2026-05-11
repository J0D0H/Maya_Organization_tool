import re
import os
import maya.cmds as cmds
import maya.mel as mel
from maya import OpenMayaUI as omui
from shiboken2 import wrapInstance
from PySide2 import QtWidgets, QtCore
 
 
# ---------------------------------------------------------------------------
# Core Functions
# ---------------------------------------------------------------------------
 
def rename_selected(prefix, base_name, suffix):
    sel = cmds.ls(selection=True)
    if not sel:
        cmds.warning("Nothing selected.")
        return []
 
    log = []
    for i, obj in enumerate(sel):
        short = obj.split("|")[-1]
        new_name = ""
        if prefix:
            new_name += prefix + "_"
        if base_name:
            new_name += base_name
        else:
            new_name += re.sub(r'\d+$', '', short)
        new_name += "_%02d" % (i + 1)
        if suffix:
            new_name += "_" + suffix
        cmds.rename(obj, new_name)
        log.append("%s  ->  %s" % (short, new_name))
    return log
 
 
def preview_rename(prefix, base_name, suffix):
    sel = cmds.ls(selection=True)
    if not sel:
        return []
 
    pairs = []
    for i, obj in enumerate(sel):
        short = obj.split("|")[-1]
        new_name = ""
        if prefix:
            new_name += prefix + "_"
        if base_name:
            new_name += base_name
        else:
            new_name += re.sub(r'\d+$', '', short)
        new_name += "_%02d" % (i + 1)
        if suffix:
            new_name += "_" + suffix
        pairs.append((short, new_name))
    return pairs
 
 
def create_standard_groups():
    groups = ["geo_grp", "rig_grp", "lights_grp", "cameras_grp", "fx_grp", "misc_grp"]
    log = []
    for grp in groups:
        if not cmds.objExists(grp):
            cmds.group(empty=True, name=grp)
            log.append("Created: " + grp)
        else:
            log.append("Already exists: " + grp)
    return log
 
 
def delete_history():
    geo = cmds.ls(type="mesh")
    if not geo:
        return ["No meshes found."]
    parents = cmds.listRelatives(geo, parent=True) or []
    if parents:
        cmds.delete(parents, constructionHistory=True)
        return ["Deleted history on %d mesh(es)." % len(parents)]
    return ["Nothing to clean."]
 
 
def remove_empty_groups():
    removed = 0
    transforms = cmds.ls(type="transform")
    for t in transforms:
        if not cmds.listRelatives(t, children=True):
            try:
                cmds.delete(t)
                removed += 1
            except Exception:
                pass
    return ["Removed %d empty group(s)." % removed]
 
 
def remove_unused_nodes():
    try:
        mel.eval('MLdeleteUnused()')
        return ["Removed unused nodes."]
    except Exception as e:
        return ["Could not remove unused nodes: " + str(e)]
 
 
def scan_scene():
    default_pattern = re.compile(
        r'^(pCube|pSphere|pCylinder|pCone|pTorus|pPlane|pDisk|pPyramid|'
        r'nurbsSphere|nurbsCylinder|nurbsCone|nurbsPlane|nurbsTorus|'
        r'polySurface|transform|group)\d*$', re.IGNORECASE
    )
    default_cams = {"persp", "top", "front", "side"}
    all_nodes = cmds.ls(dag=True, transforms=True) or []
 
    default_names = []
    duplicate_names = []
    empty_groups = []
    floating_objects = []
 
    # check for duplicate short names
    seen = {}
    for n in all_nodes:
        short = n.split("|")[-1]
        seen[short] = seen.get(short, 0) + 1
 
    for node in all_nodes:
        short = node.split("|")[-1]
        if short in default_cams:
            continue
 
        # default name
        if default_pattern.match(short):
            default_names.append(short)
 
        # duplicate name
        if seen[short] > 1:
            duplicate_names.append(short)
 
        # empty group
        if not cmds.listRelatives(node, children=True):
            if cmds.nodeType(node) == "transform":
                empty_groups.append(short)
 
        # floating (at root, not a group)
        parent = cmds.listRelatives(node, parent=True)
        shapes = cmds.listRelatives(node, shapes=True) or []
        if not parent and shapes:
            floating_objects.append(short)
 
    return {
        "Default Names":    default_names,
        "Duplicate Names":  duplicate_names,
        "Empty Groups":     empty_groups,
        "Floating Objects": floating_objects,
    }
 
 
# ---------------------------------------------------------------------------
# UI
# ---------------------------------------------------------------------------
 
def get_maya_window():
    ptr = omui.MQtUtil.mainWindow()
    return wrapInstance(int(ptr), QtWidgets.QWidget)
 
 
class SceneOrganizerUI(QtWidgets.QDialog):
 
    def __init__(self, parent=None):
        if parent is None:
            parent = get_maya_window()
        super(SceneOrganizerUI, self).__init__(parent)
 
        self.setWindowTitle("Scene Organizer")
        self.setMinimumWidth(340)
        self.setWindowFlags(self.windowFlags() | QtCore.Qt.Window)
 
        layout = QtWidgets.QVBoxLayout()
        layout.setSpacing(6)
 
        tabs = QtWidgets.QTabWidget()
        tabs.addTab(self.build_rename_tab(),  "Rename")
        tabs.addTab(self.build_groups_tab(),  "Groups")
        tabs.addTab(self.build_cleanup_tab(), "Cleanup")
        tabs.addTab(self.build_scan_tab(),    "Scan")
        layout.addWidget(tabs)
 
        # shared log
        layout.addWidget(QtWidgets.QLabel("Log:"))
        self.log = QtWidgets.QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumHeight(100)
        layout.addWidget(self.log)
 
        clear_btn = QtWidgets.QPushButton("Clear Log")
        clear_btn.clicked.connect(self.log.clear)
        layout.addWidget(clear_btn)
 
        self.setLayout(layout)
 
    # --- Rename Tab ---
 
    def build_rename_tab(self):
        w = QtWidgets.QWidget()
        layout = QtWidgets.QVBoxLayout(w)
        layout.setSpacing(6)
 
        layout.addWidget(QtWidgets.QLabel("Prefix:"))
        self.prefix_field = QtWidgets.QLineEdit()
        self.prefix_field.setPlaceholderText("e.g.  SM  or  geo")
        layout.addWidget(self.prefix_field)
 
        layout.addWidget(QtWidgets.QLabel("Base Name (leave blank to keep original):"))
        self.base_field = QtWidgets.QLineEdit()
        self.base_field.setPlaceholderText("e.g.  rock")
        layout.addWidget(self.base_field)
 
        layout.addWidget(QtWidgets.QLabel("Suffix:"))
        self.suffix_field = QtWidgets.QLineEdit()
        self.suffix_field.setPlaceholderText("e.g.  hero  or  v01")
        layout.addWidget(self.suffix_field)
 
        preview_btn = QtWidgets.QPushButton("Preview Rename")
        preview_btn.clicked.connect(self.on_preview)
        layout.addWidget(preview_btn)
 
        self.preview_list = QtWidgets.QListWidget()
        self.preview_list.setMaximumHeight(120)
        layout.addWidget(self.preview_list)
 
        rename_btn = QtWidgets.QPushButton("Apply Rename")
        rename_btn.clicked.connect(self.on_rename)
        layout.addWidget(rename_btn)
 
        layout.addStretch()
        return w
 
    # --- Groups Tab ---
 
    def build_groups_tab(self):
        w = QtWidgets.QWidget()
        layout = QtWidgets.QVBoxLayout(w)
        layout.setSpacing(6)
 
        layout.addWidget(QtWidgets.QLabel("Creates these groups if they don't exist:"))
        for grp in ["geo_grp", "rig_grp", "lights_grp", "cameras_grp", "fx_grp", "misc_grp"]:
            layout.addWidget(QtWidgets.QLabel("  " + grp))
 
        btn = QtWidgets.QPushButton("Create Standard Groups")
        btn.clicked.connect(self.on_create_groups)
        layout.addWidget(btn)
 
        layout.addStretch()
        return w
 
    # --- Cleanup Tab ---
 
    def build_cleanup_tab(self):
        w = QtWidgets.QWidget()
        layout = QtWidgets.QVBoxLayout(w)
        layout.setSpacing(6)
 
        self.chk_history = QtWidgets.QCheckBox("Delete construction history")
        self.chk_empty   = QtWidgets.QCheckBox("Remove empty groups")
        self.chk_unused  = QtWidgets.QCheckBox("Remove unused nodes")
 
        layout.addWidget(self.chk_history)
        layout.addWidget(self.chk_empty)
        layout.addWidget(self.chk_unused)
 
        btn = QtWidgets.QPushButton("Run Cleanup")
        btn.clicked.connect(self.on_cleanup)
        layout.addWidget(btn)
 
        layout.addStretch()
        return w
 
    # --- Scan Tab ---
 
    def build_scan_tab(self):
        w = QtWidgets.QWidget()
        layout = QtWidgets.QVBoxLayout(w)
        layout.setSpacing(6)
 
        btn = QtWidgets.QPushButton("Scan Scene")
        btn.clicked.connect(self.on_scan)
        layout.addWidget(btn)
 
        self.scan_tree = QtWidgets.QTreeWidget()
        self.scan_tree.setHeaderLabels(["Issue Type", "Object"])
        self.scan_tree.setColumnWidth(0, 140)
        layout.addWidget(self.scan_tree)
 
        return w
 
    # --- Slots ---
 
    def on_preview(self):
        self.preview_list.clear()
        pairs = preview_rename(
            self.prefix_field.text().strip(),
            self.base_field.text().strip(),
            self.suffix_field.text().strip(),
        )
        if not pairs:
            self.preview_list.addItem("Nothing selected.")
            return
        for old, new in pairs:
            self.preview_list.addItem("%s  ->  %s" % (old, new))
 
    def on_rename(self):
        log = rename_selected(
            self.prefix_field.text().strip(),
            self.base_field.text().strip(),
            self.suffix_field.text().strip(),
        )
        for line in log:
            self.log.appendPlainText(line)
        self.preview_list.clear()
 
    def on_create_groups(self):
        log = create_standard_groups()
        for line in log:
            self.log.appendPlainText(line)
 
    def on_cleanup(self):
        if self.chk_history.isChecked():
            for line in delete_history():
                self.log.appendPlainText(line)
        if self.chk_empty.isChecked():
            for line in remove_empty_groups():
                self.log.appendPlainText(line)
        if self.chk_unused.isChecked():
            for line in remove_unused_nodes():
                self.log.appendPlainText(line)
 
    def on_scan(self):
        self.scan_tree.clear()
        results = scan_scene()
        for issue_type, objects in results.items():
            if objects:
                parent_item = QtWidgets.QTreeWidgetItem([issue_type, ""])
                for obj in objects:
                    QtWidgets.QTreeWidgetItem(parent_item, ["", obj])
                self.scan_tree.addTopLevelItem(parent_item)
                parent_item.setExpanded(True)
        if self.scan_tree.topLevelItemCount() == 0:
            QtWidgets.QTreeWidgetItem(self.scan_tree, ["No issues found", ""])
 
 
# ---------------------------------------------------------------------------
# Launch
# ---------------------------------------------------------------------------
 
ui = None
 
def show_ui():
    global ui
    try:
        ui.close()
    except Exception:
        pass
    ui = SceneOrganizerUI()
    ui.show()
 
 
def install_to_shelf():
    script_dir = r'D:\School\Scripting for Animation\Hibbs_John_PO2\Maya_Organization_tool'

    top_shelf = mel.eval("$tmpVar=$gShelfTopLevel")

    existing_shelves = cmds.tabLayout(top_shelf, query=True, childArray=True) or []
    if "SceneOrganizer" not in existing_shelves:
        mel.eval('addNewShelfTab "SceneOrganizer"')

    command = (
        "import sys\n"
        f"sys.path.insert(0, r'{script_dir}')\n"
        "import HibbsJohn_P02_code\n"
        "import importlib\n"
        "importlib.reload(HibbsJohn_P02_code)\n"
        "HibbsJohn_P02_code.show_ui()\n"
    )

    icon_path = r'D:\School\Scripting for Animation\Hibbs_John_PO2\Maya_Organization_tool\broom.png'

    cmds.shelfButton(
        parent="SceneOrganizer",
        label="Scene Organizer",
        image=icon_path,
        command=command,
        sourceType="python",
        annotation="Scene Organizer Tool",
    )