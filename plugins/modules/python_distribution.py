#!/usr/bin/python

# copyright (c) 2019, Matthias Dellweg
# GNU General Public License v3.0+ (see LICENSE or https://www.gnu.org/licenses/gpl-3.0.txt)


DOCUMENTATION = r"""
---
module: python_distribution
short_description: Manage python distributions of a pulp api server instance
description:
  - "This performs CRUD operations on python distributions in a pulp api server instance."
options:
  name:
    description:
      - Name of the distribution to query or manipulate
    type: str
    required: false
  base_path:
    description:
      - Base path to distribute a publication
    type: str
    required: false
  publication:
    description:
      - Href of the publication to be served
    type: str
    required: false
  content_guard:
    description:
      - Name of the content guard for the served content
      - Or the empty string to remove the content guard
    type: str
    required: false
  remote:
    description:
      - Name of the remote source to add to this distribution
      - Or the empty string to remove the remote
    type: str
    required: false
  repository:
    description:
      - Name of the repository of which the latest RepositoryVersion will be served
      - Can be combined with the O(version) option to serve a specific version
    type: str
    required: false
  version:
    description:
      - Version number of the repository to be served
      - Requires the O(repository) option to be set
      - If omitted, the latest RepositoryVersion of the repository is served
      - Requires pulp_python >= 3.21 on the server
    type: int
    required: false
    version_added: "0.5.0"
extends_documentation_fragment:
  - pulp.squeezer.pulp.entity_state
  - pulp.squeezer.pulp
author:
  - Matthias Dellweg (@mdellweg)
  - Daniel Ziegenberg (@ziegenberg)
"""

EXAMPLES = r"""
- name: Read list of python distributions
  pulp.squeezer.python_distribution:
    pulp_url: https://pulp.example.org
    username: admin
    password: password
  register: distribution_status
- name: Report pulp python distributions
  debug:
    var: distribution_status

- name: Create a python distribution
  pulp.squeezer.python_distribution:
    pulp_url: https://pulp.example.org
    username: admin
    password: password
    name: new_python_distribution
    base_path: new/python/dist
    publication: /pub/api/v3/publications/python/python/aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa/
    state: present

- name: Create a python distribution that serves the latest repository version
  pulp.squeezer.python_distribution:
    pulp_url: https://pulp.example.org
    username: admin
    password: password
    name: new_python_distribution
    base_path: new/python/dist
    repository: my_python_repository
    state: present

- name: Create a python distribution that serves a specific repository version
  pulp.squeezer.python_distribution:
    pulp_url: https://pulp.example.org
    username: admin
    password: password
    name: new_python_distribution
    base_path: new/python/dist
    repository: my_python_repository
    version: 3
    state: present

- name: Create a python destribution with remote for pull-through caching
  pulp.squeezer.python_distribution:
    pulp_url: https://pulp.example.org
    username: admin
    password: password
    name: new_python_distribution
    base_path: new/python/dist
    remote: new_remote
    state: present

- name: Delete a python distribution
  pulp.squeezer.python_distribution:
    pulp_url: https://pulp.example.org
    username: admin
    password: password
    name: new_python_distribution
    state: absent
"""

RETURN = r"""
  distributions:
    description: List of python distributions
    type: list
    returned: when no name is given
  distribution:
    description: Python distribution details
    type: dict
    returned: when name is given
"""


import traceback

from ansible_collections.pulp.squeezer.plugins.module_utils.pulp_glue import (
    PulpEntityAnsibleModule,
)

try:
    from pulp_glue.core.context import PulpContentGuardContext
    from pulp_glue.python.context import (
        PulpPythonDistributionContext,
        PulpPythonRemoteContext,
        PulpPythonRepositoryContext,
    )

    # Fix this in pulp-glue
    if "content_guard" not in PulpPythonDistributionContext.NULLABLES:
        PulpPythonDistributionContext.NULLABLES.add("content_guard")
    if "remote" not in PulpPythonDistributionContext.NULLABLES:
        PulpPythonDistributionContext.NULLABLES.add("remote")

    PULP_GLUE_IMPORT_ERR = None
except ImportError:
    PULP_GLUE_IMPORT_ERR = traceback.format_exc()
    PulpPythonDistributionContext = None


def main():
    with PulpEntityAnsibleModule(
        context_class=PulpPythonDistributionContext,
        entity_singular="distribution",
        entity_plural="distributions",
        import_errors=[("pulp-glue", PULP_GLUE_IMPORT_ERR)],
        argument_spec={
            "name": {},
            "base_path": {},
            "publication": {},
            "content_guard": {},
            "remote": {},
            "repository": {},
            "version": {"type": "int"},
        },
        required_if=[
            ("state", "present", ["name", "base_path"]),
            ("state", "absent", ["name"]),
        ],
        required_by={
            "version": ["repository"],
        },
    ) as module:
        content_guard_name = module.params["content_guard"]
        remote_name = module.params["remote"]
        repository_name = module.params["repository"]
        version = module.params["version"]

        natural_key = {
            "name": module.params["name"],
        }
        desired_attributes = {
            key: module.params[key]
            for key in ["base_path", "publication"]
            if module.params[key] is not None
        }

        if content_guard_name is not None:
            if content_guard_name:
                content_guard_ctx = PulpContentGuardContext(
                    module.pulp_ctx, entity={"name": content_guard_name}
                )
                desired_attributes["content_guard"] = content_guard_ctx.pulp_href
            else:
                desired_attributes["content_guard"] = ""

        if remote_name is not None:
            if remote_name:
                remote_ctx = PulpPythonRemoteContext(module.pulp_ctx, entity={"name": remote_name})
                desired_attributes["remote"] = remote_ctx.pulp_href
            else:
                desired_attributes["remote"] = ""

        if repository_name is not None:
            if repository_name:
                repository_ctx = PulpPythonRepositoryContext(
                    module.pulp_ctx, entity={"name": repository_name}
                )
                desired_attributes["repository"] = repository_ctx.pulp_href
                if version is not None:
                    desired_attributes["version"] = version
            else:
                desired_attributes["repository"] = ""

        module.process(natural_key, desired_attributes)


if __name__ == "__main__":
    main()
