#  Copyright 2026 Zeppelin Bend Pty Ltd
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at https://mozilla.org/MPL/2.0/.

from dataclasses import dataclass, field

from graphql import (
    GraphQLInputType,
    GraphQLNamedType,
    GraphQLType,
    get_named_type,
    is_enum_type,
    is_input_object_type,
    is_list_type,
    is_non_null_type,
    is_scalar_type,
)

BUILTIN_SCALARS = {"Boolean": "bool", "Float": "double", "ID": "String", "Int": "int", "String": "String"}

ENUMS = "enums.dart"
INPUT_TYPES = "input_types.dart"
TYPING_FIELDS = "custom_typing_fields.dart"
CUSTOM_FIELDS = "custom_fields.dart"
QUERIES = "custom_queries.dart"
MUTATIONS = "custom_mutations.dart"

BASE_MODEL = "base_model.dart"
BASE_OPERATION = "base_operation.dart"

LINT_SUPPRESSIONS = "// ignore_for_file: type=lint, deprecated_member_use_from_same_package"


@dataclass
class DartFile:
    """A generated Dart library; tracks which sibling and base libraries its code references."""

    name: str
    scalars: dict[str, str]
    base_imports: set[str] = field(default_factory=set)
    sibling_imports: set[str] = field(default_factory=set)
    body: list[str] = field(default_factory=list)

    def use_base(self, library: str) -> None:
        self.base_imports.add(library)

    def use_sibling(self, library: str) -> None:
        if library != self.name:
            self.sibling_imports.add(library)

    def emit(self, *lines: str) -> None:
        self.body.extend(lines)

    def input_type(self, type_: GraphQLType) -> str:
        """Dart type for a value sent to the server: an argument or an input object field."""
        if is_non_null_type(type_):
            return self._non_null_input_type(type_.of_type)
        return f"{self._non_null_input_type(type_)}?"

    def _non_null_input_type(self, type_: GraphQLType) -> str:
        if is_list_type(type_):
            return f"List<{self.input_type(type_.of_type)}>"
        return self.named_input_type(get_named_type(type_))

    def named_input_type(self, named: GraphQLNamedType) -> str:
        if is_scalar_type(named):
            return self.scalars.get(named.name) or BUILTIN_SCALARS.get(named.name, "Object")
        if is_enum_type(named):
            self.use_sibling(ENUMS)
        elif is_input_object_type(named):
            self.use_sibling(INPUT_TYPES)
        else:
            raise ValueError(f"{named.name} can't be used as an input type")
        return named.name

    def render(self, license_header: str | None, base_import: str) -> str:
        lines: list[str] = []
        if license_header:
            lines += [f"//{(' ' + line) if line else ''}" for line in license_header.strip("\n").splitlines()]
            lines.append("")
        lines += ["// GENERATED CODE - DO NOT MODIFY BY HAND.", LINT_SUPPRESSIONS, ""]
        # Package imports, then relative imports, each section followed by a blank line.
        for section in (
            [f"import '{base_import}/{lib}';" for lib in sorted(self.base_imports)],
            [f"import '{lib}';" for lib in sorted(self.sibling_imports)],
        ):
            if section:
                lines += section + [""]
        lines += self.body
        while lines and lines[-1] == "":
            lines.pop()
        return "\n".join(lines) + "\n"


def is_required_argument(type_: GraphQLInputType, has_default: bool) -> bool:
    return is_non_null_type(type_) and not has_default
