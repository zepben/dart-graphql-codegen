#  Copyright 2026 Zeppelin Bend Pty Ltd
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at https://mozilla.org/MPL/2.0/.

from graphql import GraphQLInputObjectType, is_non_null_type

from dart_graphql_codegen.dart_file import BASE_MODEL, DartFile
from dart_graphql_codegen.naming import INPUT_MEMBERS, check_unique, dart_string, deprecated, doc_comment, member_name


def generate_input_types(file: DartFile, inputs: list[GraphQLInputObjectType]) -> None:
    for input_type in inputs:
        file.use_base(BASE_MODEL)
        fields = [(name, member_name(name, INPUT_MEMBERS), f) for name, f in input_type.fields.items()]
        check_unique(input_type.name, [(name, dart_name) for name, dart_name, _ in fields])

        file.emit(*doc_comment(input_type.description))
        file.emit(f"class {input_type.name} extends GraphQLInput {{")
        if fields:
            file.emit(f"  const {input_type.name}({{")
            for _, dart_name, f in fields:
                required = "required " if is_non_null_type(f.type) else ""
                file.emit(f"    {required}this.{dart_name},")
            file.emit("  });")
        else:
            file.emit(f"  const {input_type.name}();")

        for _, dart_name, f in fields:
            file.emit("")
            file.emit(*doc_comment(f.description, "  "))
            file.emit(*deprecated(f.deprecation_reason, "  "))
            file.emit(f"  final {file.input_type(f.type)} {dart_name};")

        # Null fields are dropped rather than sent as explicit nulls.
        file.emit("", "  @override", "  Map<String, Object?> toJson() => {")
        for name, dart_name, f in fields:
            entry = f"{dart_string(name)}: encodeGraphQLValue({dart_name})"
            if is_non_null_type(f.type):
                file.emit(f"        {entry},")
            else:
                file.emit(f"        if ({dart_name} != null) {entry},")
        file.emit("      };", "}", "")
