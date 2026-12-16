#  Copyright 2026 Zeppelin Bend Pty Ltd
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""``custom_typing_fields.dart`` and ``custom_fields.dart``: the selection builders for each output type.

For an object type ``Study`` this generates:

* ``StudyGraphQLField`` - a field selectable on ``Study``. Leaf fields of ``Study`` are instances of it,
  and every builder for a type nested in ``Study`` implements it, so ``StudyFields.fields`` only
  accepts things that can actually be selected on ``Study``.
* ``StudyFields`` - static members for each field of ``Study`` plus ``allFields``.

Interfaces and unions get ``<Name>Interface`` / ``<Name>Union`` builders with ``on`` for inline fragments.
"""

from typing import TypeAlias, Union

from graphql import (
    GraphQLField,
    GraphQLInterfaceType,
    GraphQLNamedType,
    GraphQLObjectType,
    GraphQLUnionType,
    get_named_type,
    is_interface_type,
    is_object_type,
    is_union_type,
)

from dart_graphql_codegen.dart_file import BASE_OPERATION, TYPING_FIELDS, DartFile
from dart_graphql_codegen.generators.arguments import construct, has_required_arguments
from dart_graphql_codegen.naming import FIELD_MEMBERS, check_unique, dart_string, deprecated, doc_comment, member_name

CompositeType: TypeAlias = Union[GraphQLObjectType, GraphQLInterfaceType, GraphQLUnionType]


def is_composite(type_: GraphQLNamedType) -> bool:
    return is_object_type(type_) or is_interface_type(type_) or is_union_type(type_)


def builder_name(type_: CompositeType) -> str:
    if is_interface_type(type_):
        return f"{type_.name}Interface"
    if is_union_type(type_):
        return f"{type_.name}Union"
    return f"{type_.name}Fields"


def typing_name(type_: GraphQLNamedType) -> str:
    return f"{type_.name}GraphQLField"


def generate_typing_fields(file: DartFile, types: list[CompositeType]) -> None:
    for type_ in types:
        file.use_base(BASE_OPERATION)
        name = typing_name(type_)
        file.emit(
            f"class {name} extends GraphQLField {{",
            f"  {name}(super.fieldName, {{super.arguments}});",
            "",
            "  @override",
            f"  {name} alias(String alias) {{",
            "    super.alias(alias);",
            "    return this;",
            "  }",
            "}",
            "",
        )


def parent_types(types: list[CompositeType]) -> dict[str, set[str]]:
    """For each composite type, the types it appears as a field of."""
    parents: dict[str, set[str]] = {}
    for type_ in types:
        if is_union_type(type_):
            continue
        for f in type_.fields.values():
            named = get_named_type(f.type)
            if is_composite(named):
                parents.setdefault(named.name, set()).add(type_.name)
    return parents


def generate_custom_fields(file: DartFile, types: list[CompositeType], all_fields_max_depth: int | None = None) -> None:
    file.use_base(BASE_OPERATION)
    file.use_sibling(TYPING_FIELDS)
    parents = parent_types(types)
    for type_ in types:
        _generate_builder(file, type_, sorted(parents.get(type_.name, ())), all_fields_max_depth)


def _generate_builder(file: DartFile, type_: CompositeType, parents: list[str], all_fields_max_depth: int | None) -> None:
    cls = builder_name(type_)
    selection = typing_name(type_)
    abstract = not is_object_type(type_)
    base = "GraphQLAbstractField" if abstract else "GraphQLObjectField"
    implements = f" implements {', '.join(p + 'GraphQLField' for p in parents)}" if parents else ""

    file.emit(*doc_comment(type_.description))
    file.emit(f"class {cls} extends {base}<{selection}>{implements} {{")
    file.emit(f"  {cls}(super.fieldName, {{super.arguments}});")

    fields: dict[str, GraphQLField] = {} if is_union_type(type_) else dict(type_.fields)
    members = [(name, member_name(name, FIELD_MEMBERS)) for name in fields]
    if is_union_type(type_):
        members.append(("__typename", member_name("__typename", FIELD_MEMBERS)))
    check_unique(type_.name, members)

    all_fields: list[str] = []
    for name, dart_name in members:
        if name == "__typename" and is_union_type(type_):
            file.emit("", f"  static {selection} get {dart_name} => {selection}('__typename');")
            all_fields.append(f"{cls}.{dart_name}")
            continue

        f = fields[name]
        named = get_named_type(f.type)
        returned = builder_name(named) if is_composite(named) else selection
        parameters, call = construct(file, type_.name, returned, name, f.args)

        file.emit("")
        file.emit(*doc_comment(f.description, "  "))
        file.emit(*deprecated(f.deprecation_reason, "  "))
        if f.args or is_composite(named):
            file.emit(f"  static {returned} {dart_name}({parameters}) => {call};")
        else:
            file.emit(f"  static {returned} get {dart_name} => {call};")

        if has_required_arguments(f.args):
            continue
        accessor = f"{cls}.{dart_name}" + ("()" if f.args or is_composite(named) else "")
        if is_composite(named):
            # selectAll drops the field when nothing is left to select on it, which would be invalid.
            all_fields.append(
                f"if (nested && !path.contains({dart_string(named.name)})) "
                f"...selectAll<{builder_name(named)}, {typing_name(named)}>("
                f"{accessor}, {builder_name(named)}.allFields(maxDepth: depth, visited: path))"
            )
        else:
            all_fields.append(accessor)

    max_depth = "int? maxDepth" if all_fields_max_depth is None else f"int? maxDepth = {all_fields_max_depth}"
    file.emit(
        "",
        f"  /// Every field of [{cls}], recursing at most [maxDepth] levels into nested types (`null` for no",
        "  /// limit). Recursion also stops at a type already being expanded, nested types with nothing left",
        "  /// to select are left out, and fields with required arguments are skipped.",
        f"  static List<{selection}> allFields({{{max_depth}, Set<String> visited = const {{}}}}) {{",
    )
    if any(entry.startswith("if (") for entry in all_fields):
        file.emit(
            f"    final path = {{...visited, {dart_string(type_.name)}}};",
            "    final nested = maxDepth == null || maxDepth > 0;",
            "    final depth = maxDepth == null ? null : maxDepth - 1;",
        )
    file.emit("    return [")
    file.emit(*(f"      {entry}," for entry in all_fields))
    file.emit("    ];", "  }")

    file.emit(
        "",
        "  @override",
        f"  {cls} fields(List<{selection}> subfields) {{",
        "    super.fields(subfields);",
        "    return this;",
        "  }",
        "",
        "  @override",
        f"  {cls} alias(String alias) {{",
        "    super.alias(alias);",
        "    return this;",
        "  }",
    )
    if abstract:
        file.emit(
            "",
            "  @override",
            f"  {cls} on(String typeName, List<GraphQLField> subfields) {{",
            "    super.on(typeName, subfields);",
            "    return this;",
            "  }",
        )
    file.emit("}", "")
