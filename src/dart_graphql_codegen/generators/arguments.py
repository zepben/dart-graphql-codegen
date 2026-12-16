#  Copyright 2026 Zeppelin Bend Pty Ltd
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at https://mozilla.org/MPL/2.0/.

from graphql import GraphQLArgument, Undefined

from dart_graphql_codegen.dart_file import BASE_OPERATION, DartFile, is_required_argument
from dart_graphql_codegen.naming import check_unique, dart_string, deprecated, member_name


def has_required_arguments(args: dict[str, GraphQLArgument]) -> bool:
    return any(is_required_argument(a.type, a.default_value is not Undefined) for a in args.values())


def construct(file: DartFile, owner: str, class_name: str, field_name: str, args: dict[str, GraphQLArgument]) -> tuple[str, str]:
    """Return the Dart parameter list and constructor call for a field selection.

    Required arguments become positional parameters and the rest optional named ones, as in the
    Python client.
    """
    if not args:
        return "", f"{class_name}({dart_string(field_name)})"

    file.use_base(BASE_OPERATION)
    names = [(name, member_name(name)) for name in args]
    check_unique(f"{owner}.{field_name}", names)

    required: list[str] = []
    optional: list[str] = []
    entries: list[str] = []
    for name, dart_name in names:
        arg = args[name]
        annotation = "".join(a + " " for a in deprecated(arg.deprecation_reason))
        dart_type = file.input_type(arg.type)
        if is_required_argument(arg.type, arg.default_value is not Undefined):
            required.append(f"{annotation}{dart_type} {dart_name}")
        else:
            nullable = dart_type if dart_type.endswith("?") else f"{dart_type}?"
            optional.append(f"{annotation}{nullable} {dart_name}")
        entries.append(f"{dart_string(name)}: GraphQLArgument({dart_string(str(arg.type))}, {dart_name})")

    parameters = ", ".join(required)
    if optional:
        parameters += (", " if required else "") + "{" + ", ".join(optional) + "}"
    call = f"{class_name}({dart_string(field_name)}, arguments: {{{', '.join(entries)}}})"
    return parameters, call
