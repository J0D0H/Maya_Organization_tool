# Maya_Organization_tool
A tool to help organize fix and validate maya scenes

The Scene organizer is a Maya 2024 tool in python with PySide2 that allows animators to clean and organize scene heirarchys. It is designed for all steps in the animation pipeline and deals with inconsistant naming and disorganization.

The tool opens from a custom shelf button into a floating window that only requries one install script.

The tool has 4 tabs, the rename tab alows artist to select objects, add prefixes, base name changes, or suffixes to groups of items and automatically applies renames. The groups tab creates top level groups for each step in the pipeline. The cleanup tab alows the user to delete history, empty groups, and remove unused nodes. And lastly the Scan tab checks the chole scene for duplicates, emptys and floating objects with no parent. At the end all actions are logged for the artist to note changes.