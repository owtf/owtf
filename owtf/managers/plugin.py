"""
owtf.managers.plugin
~~~~~~~~~~~~~~~~~~~~
This module manages the plugins and their dependencies
"""

import hashlib
import importlib.util
import json
import os
import re

from owtf.models.plugin import Plugin
from owtf.models.test_group import TestGroup
from owtf.settings import PLUGINS_DIR
from owtf.utils.error import abort_framework
from owtf.utils.file import FileOperations

TEST_GROUPS = ["web", "network", "auxiliary"]


def _safe_module_name(prefix, plugin_path):
    """Build a deterministic, import-safe module name for a plugin file."""
    module_stub = os.path.splitext(os.path.basename(plugin_path))[0]
    module_stub = re.sub(r"[^0-9a-zA-Z_]", "_", module_stub)
    digest = hashlib.md5(plugin_path.encode("utf-8")).hexdigest()[:10]
    return "{0}_{1}_{2}".format(prefix, module_stub, digest)


def _load_module_from_path(module_name, plugin_path):
    """Load a Python module from a filesystem path."""
    spec = importlib.util.spec_from_file_location(module_name, plugin_path)
    if spec is None or spec.loader is None:
        abort_framework("Unable to load plugin module from path: {0}".format(plugin_path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def get_test_groups_config(file_path):
    """Reads the test groups from a config file

    .. note::
        This needs to be a list instead of a dictionary to preserve order in python < 2.7

    :param file_path: The path to the config file
    :type file_path: `str`
    :return: List of test groups
    :rtype: `list`
    """
    test_groups = []
    config_file = FileOperations.open(file_path, "r").read().splitlines()
    for line in config_file:
        if "#" == line[0]:
            continue  # Skip comments
        try:
            code, priority, descrip, hint, url = line.strip().split(" | ")
        except ValueError:
            abort_framework("Problem in Test Groups file: '{!s}' -> Cannot parse line: {!s}".format(file_path, line))
        if len(descrip) < 2:
            descrip = hint
        if len(hint) < 2:
            hint = ""
        test_groups.append(
            {
                "code": code,
                "priority": priority,
                "descrip": descrip,
                "hint": hint,
                "url": url,
            }
        )
    return test_groups


def load_test_groups(session, file_default, file_fallback, plugin_group):
    """Load test groups into the DB.

    :param test_groups_file: The path to the test groups config
    :type test_groups_file: `str`
    :param plugin_group: Plugin group to load
    :type plugin_group: `str`
    :return: None
    :rtype: None
    """
    file_path = file_default
    if not os.path.isfile(file_default):
        file_path = file_fallback
    test_groups = get_test_groups_config(file_path)
    for group in test_groups:
        session.merge(
            TestGroup(
                code=group["code"],
                priority=group["priority"],
                descrip=group["descrip"],
                hint=group["hint"],
                url=group["url"],
                group=plugin_group,
            )
        )
    session.commit()


def load_plugins(session):
    """Loads the plugins from the filesystem and updates their info.

    .. note::
        Walks through each sub-directory of `PLUGINS_DIR`.
        For each file, loads it thanks to the imp module.
        Updates the database with the information for each plugin:

            + 'title': the title of the plugin
            + 'name': the name of the plugin
            + 'code': the internal code of the plugin
            + 'group': the group of the plugin (ex: web)
            + 'type': the type of the plugin (ex: active, passive, ...)
            + 'descrip': the description of the plugin
            + 'file': the filename of the plugin
            + 'internet_res': does the plugin use internet resources?

    :return: None
    :rtype: None
    """
    # TODO: When the -t, -e or -o is given to OWTF command line, only load
    # the specific plugins (and not all of them like below).
    # Retrieve the list of the plugins (sorted) from the directory given by
    # 'PLUGIN_DIR'.
    plugins = []
    for root, _, files in os.walk(PLUGINS_DIR):
        plugins.extend([os.path.join(root, filename) for filename in files if filename.endswith("py")])
    plugins = sorted(plugins)
    # Retrieve the information of the plugin.
    for plugin_path in plugins:
        # Only keep the relative path to the plugin
        plugin = plugin_path.replace(PLUGINS_DIR, "")
        # TODO: Using os.path.sep might not be portable especially on
        # Windows platform since it allows '/' and '\' in the path.
        # Retrieve the group, the type and the file of the plugin.
        # Ensure all empty strings are removed from the list
        chunks = list(filter(None, plugin.split(os.path.sep)))
        # TODO: Ensure that the variables group, type and file exist when
        # the length of chunks is less than 3.
        if len(chunks) != 3:
            # Skip helper modules or unexpected paths (e.g. plugins/base.py).
            continue
        group, plugin_type, filename = chunks
        # Retrieve the internal name and code of the plugin.
        file_stem = os.path.splitext(filename)[0]
        if "@" not in file_stem:
            # Skip files that are not OWTF plugins.
            continue
        name, code = file_stem.split("@", 1)
        # Only load the plugin if in XXX_TEST_GROUPS configuration (e.g. web_testgroups.cfg)
        if session.query(TestGroup).get(code) is None:
            continue
        # Load the plugin as a module.
        plugin_module = _load_module_from_path(
            _safe_module_name("owtf_plugin", plugin_path),
            plugin_path,
        )
        # Try te retrieve the `attr` dictionary from the module and convert
        # it to json in order to save it into the database.
        attr = None
        try:
            attr = json.dumps(plugin_module.ATTR)
        except AttributeError:  # The plugin didn't define an attr dict.
            pass
        # Save the plugin into the database.
        session.merge(
            Plugin(
                key="{!s}@{!s}".format(plugin_type, code),
                group=group,
                type=plugin_type,
                title=name.title().replace("_", " "),
                name=name,
                code=code,
                file=filename,
                descrip=plugin_module.DESCRIPTION,
                attr=attr,
            )
        )
    session.commit()


def get_types_for_plugin_group(session, plugin_group):
    """Get available plugin types for a plugin group

    :param plugin_group: Plugin group
    :type plugin_group: `str`
    :return: List of available plugin types
    :rtype: `list`
    """
    plugin_types = session.query(Plugin.type).filter_by(group=plugin_group).distinct().all()
    plugin_types = [i[0] for i in plugin_types]
    return plugin_types


def plugin_gen_query(session, criteria):
    """Generate a SQLAlchemy query based on the filter criteria.

    Uses an outer join to keep legacy plugin rows visible if their test-group
    metadata is missing. Approved community plugins receive a synthetic test
    group when they are mirrored into this table.
    """
    query = session.query(Plugin).outerjoin(TestGroup, Plugin.code == TestGroup.code)
    if criteria.get("type") is not None and criteria["type"] != "":
        if isinstance(criteria["type"], str):
            query = query.filter(Plugin.type == criteria["type"])
        if isinstance(criteria["type"], list):
            query = query.filter(Plugin.type.in_(criteria["type"]))
    if criteria.get("group") is not None and criteria["group"] != "":
        if isinstance(criteria["group"], str):
            query = query.filter(Plugin.group == criteria["group"])
        if isinstance(criteria["group"], list):
            query = query.filter(Plugin.group.in_(criteria["group"]))
    if criteria.get("code") is not None and criteria["code"] != "":
        if isinstance(criteria["code"], str):
            query = query.filter(Plugin.code == criteria["code"])
        if isinstance(criteria["code"], list):
            query = query.filter(Plugin.code.in_(criteria["code"]))
    if criteria.get("name") is not None and criteria["name"] != "":
        if isinstance(criteria["name"], str):
            query = query.filter(Plugin.name == criteria["name"])
        if isinstance(criteria["name"], list):
            query = query.filter(Plugin.name.in_(criteria["name"]))
    return query.order_by(TestGroup.priority.desc().nullslast())


def get_all_plugin_dicts(session, criteria=None):
    """Get plugin dicts based on filter criteria.

    Community plugins are persisted into the plugins table on approval
    (see owtf.managers.community_plugin), so they come back through the
    standard query alongside built-in ones. They carry
    ``source="community"`` and an absolute ``file_path``.
    """
    criteria = dict(criteria or {})
    if "code" in criteria:
        criteria["code"] = Plugin.name_to_code(session, criteria["code"])
    return [obj.to_dict() for obj in plugin_gen_query(session, criteria).all()]


def get_plugins_by_type(session, plugin_type):
    """Get plugins based on type argument

    :param plugin_type: Plugin type
    :type plugin_type: `str`
    :return: List of plugin dicts
    :rtype: `list`
    """
    return get_all_plugin_dicts(session, {"type": plugin_type})


def get_plugins_by_group(session, plugin_group):
    """Get plugins by plugin group

    :param plugin_group: Plugin group
    :type plugin_group: `str`
    :return: List of plugin dicts
    :rtype: `list`
    """
    return get_all_plugin_dicts(session, {"group": plugin_group})


def get_plugins_by_group_type(session, plugin_group, plugin_type):
    """Get plugins by group and plugin type

    :param plugin_group: Plugin group
    :type plugin_group: `str`
    :param plugin_type: plugin type
    :type plugin_type: `str`
    :return: List of plugin dicts
    :rtype: `list`
    """
    return get_all_plugin_dicts(session, {"type": plugin_type, "group": plugin_group})
