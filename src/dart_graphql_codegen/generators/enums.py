#  Copyright 2026 Zeppelin Bend Pty Ltd
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at https://mozilla.org/MPL/2.0/.

from graphql import GraphQLEnumType

from dart_graphql_codegen.dart_file import BASE_MODEL, DartFile
from dart_graphql_codegen.naming import ENUM_MEMBERS, check_unique, dart_string, deprecated, doc_comment, member_name


def generate_enums(file: DartFile, enums: list[GraphQLEnumType]) -> None:
    for enum in enums:
        file.use_base(BASE_MODEL)
        names = [(value_name, member_name(value_name, ENUM_MEMBERS)) for value_name in enum.values]
        check_unique(enum.name, names)

        file.emit(*doc_comment(enum.description))
        file.emit(f"enum {enum.name} implements GraphQLEnum {{")
        for index, (value_name, dart_name) in enumerate(names):
            value = enum.values[value_name]
            terminator = ";" if index == len(names) - 1 else ","
            file.emit(*doc_comment(value.description, "  "))
            file.emit(*deprecated(value.deprecation_reason, "  "))
            file.emit(f"  {dart_name}({dart_string(value_name)}){terminator}")
        file.emit(
            "",
            f"  const {enum.name}(this.value);",
            "",
            "  @override",
            "  final String value;",
            "",
            f"  /// The [{enum.name}] whose GraphQL name is [value].",
            f"  static {enum.name} fromValue(String value) => values.firstWhere(",
            "        (e) => e.value == value,",
            f"        orElse: () => throw ArgumentError.value(value, 'value', {dart_string('Unknown ' + enum.name)}),",
            "      );",
            "}",
            "",
        )
