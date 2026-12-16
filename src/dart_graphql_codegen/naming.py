#  Copyright 2026 Zeppelin Bend Pty Ltd
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Dart identifier, literal and comment helpers."""

from collections.abc import Iterable

DART_RESERVED = frozenset(
    {
        "assert", "await", "break", "case", "catch", "class", "const", "continue", "default", "do",
        "else", "enum", "extends", "false", "final", "finally", "for", "if", "in", "is", "new",
        "null", "rethrow", "return", "super", "switch", "this", "throw", "true", "try", "var",
        "void", "while", "with", "yield",
    }
)

# A Dart class can't declare a static member with the same name as an instance member it
# declares or inherits, so generated statics must avoid these.
OBJECT_MEMBERS = frozenset({"hashCode", "noSuchMethod", "runtimeType", "toString"})
FIELD_MEMBERS = OBJECT_MEMBERS | {
    "alias",
    "allFields",
    "fieldName",
    "fields",
    "getFormattedVariables",
    "on",
    "selectAll",  # A base function, called unqualified from allFields.
    "toAst",
}
INPUT_MEMBERS = OBJECT_MEMBERS | {"toJson"}
ENUM_MEMBERS = OBJECT_MEMBERS | {"fromValue", "index", "name", "value", "values"}

# Names declared by the committed base library; generated types must not shadow them. Clients add
# their own names (e.g. EasClient) with `reserved_type_names`.
BASE_TYPE_NAMES = frozenset(
    {
        "BaseClient",
        "Client",
        "GraphQLAbstractField",
        "GraphQLArgument",
        "GraphQLClientError",
        "GraphQLClientGraphQLError",
        "GraphQLClientGraphQLMultiError",
        "GraphQLClientHttpError",
        "GraphQLClientInvalidResponseError",
        "GraphQLEnum",
        "GraphQLField",
        "GraphQLInput",
        "GraphQLLeafField",
        "GraphQLObjectField",
        "GraphQLQuery",
        "Mutation",
        "OperationType",
        "Query",
    }
)


def lower_camel(name: str) -> str:
    """``TAP_OPTIMIZATION`` -> ``tapOptimization``, ``mRID`` -> ``mRID``, ``__typename`` -> ``typename``."""
    parts = [p for p in name.split("_") if p]
    if not parts:
        raise ValueError(f"Can't make a Dart identifier from {name!r}")

    def lower_first(part: str) -> str:
        return part.lower() if part.isupper() else part[0].lower() + part[1:]

    def upper_first(part: str) -> str:
        return part.capitalize() if part.isupper() else part[0].upper() + part[1:]

    return lower_first(parts[0]) + "".join(upper_first(p) for p in parts[1:])


def escape(name: str, reserved: Iterable[str] = ()) -> str:
    if name in DART_RESERVED or name in reserved:
        return f"{name}$"
    return name


def member_name(graphql_name: str, reserved: Iterable[str] = ()) -> str:
    return escape(lower_camel(graphql_name), reserved)


def check_unique(owner: str, names: Iterable[tuple[str, str]]) -> None:
    """Fail on two GraphQL names mapping to the same Dart name, e.g. ``fooBar`` and ``foo_bar``."""
    seen: dict[str, str] = {}
    for graphql_name, dart_name in names:
        if dart_name in seen:
            raise ValueError(
                f"{owner}: {seen[dart_name]!r} and {graphql_name!r} both map to Dart name {dart_name!r}"
            )
        seen[dart_name] = graphql_name


def dart_string(value: str) -> str:
    escaped = (
        value.replace("\\", "\\\\")
        .replace("'", "\\'")
        .replace("$", "\\$")
        .replace("\n", "\\n")
        .replace("\r", "\\r")
    )
    return f"'{escaped}'"


def doc_comment(description: str | None, indent: str = "") -> list[str]:
    if not description:
        return []
    return [f"{indent}///{(' ' + line.rstrip()) if line.strip() else ''}" for line in description.strip().splitlines()]


def deprecated(reason: str | None, indent: str = "") -> list[str]:
    if reason is None:
        return []
    return [f"{indent}@Deprecated({dart_string(reason or 'Deprecated')})"]
