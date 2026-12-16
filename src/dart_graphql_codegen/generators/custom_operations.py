#  Copyright 2026 Zeppelin Bend Pty Ltd
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""``custom_queries.dart`` / ``custom_mutations.dart``: the ``Query`` and ``Mutation`` entry points."""

from graphql import GraphQLObjectType, get_named_type

from dart_graphql_codegen.dart_file import BASE_OPERATION, CUSTOM_FIELDS, DartFile
from dart_graphql_codegen.generators.arguments import construct
from dart_graphql_codegen.generators.custom_fields import builder_name, is_composite
from dart_graphql_codegen.naming import OBJECT_MEMBERS, check_unique, deprecated, doc_comment, member_name


def generate_operations(file: DartFile, class_name: str, root: GraphQLObjectType | None) -> None:
    file.emit(f"abstract final class {class_name} {{")
    fields = dict(root.fields) if root else {}
    members = [(name, member_name(name, OBJECT_MEMBERS)) for name in fields]
    check_unique(class_name, members)

    for index, (name, dart_name) in enumerate(members):
        f = fields[name]
        named = get_named_type(f.type)
        if is_composite(named):
            file.use_sibling(CUSTOM_FIELDS)
            returned = builder_name(named)
        else:
            file.use_base(BASE_OPERATION)
            returned = "GraphQLLeafField"
        parameters, call = construct(file, class_name, returned, name, f.args)

        if index:
            file.emit("")
        file.emit(*doc_comment(f.description, "  "))
        file.emit(*deprecated(f.deprecation_reason, "  "))
        file.emit(f"  static {returned} {dart_name}({parameters}) => {call};")
    file.emit("}")
