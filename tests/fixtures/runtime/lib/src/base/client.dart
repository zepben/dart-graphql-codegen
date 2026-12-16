// Copyright 2026 Zeppelin Bend Pty Ltd
//
// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

import 'package:gql/ast.dart';
import 'package:gql/language.dart';

import 'base_client.dart';
import 'base_operation.dart';

/// Builds GraphQL operations from [GraphQLField]s and executes them.
class Client extends BaseClient {
  Client(super.url, {super.headers, super.httpClient});

  Future<Map<String, dynamic>> executeCustomOperation(
    List<GraphQLField> fields, {
    required OperationType operationType,
    required String operationName,
  }) async {
    final selections = [
      for (final (index, field) in fields.indexed) field.toAst(index),
    ];
    final variables = {
      for (final field in fields) ...field.getFormattedVariables(),
    };
    final document = DocumentNode(
      definitions: [
        OperationDefinitionNode(
          type: operationType,
          name: NameNode(value: operationName),
          variableDefinitions: [
            for (final MapEntry(:key, :value) in variables.entries)
              VariableDefinitionNode(
                variable: VariableNode(name: NameNode(value: key)),
                type: parseTypeNode(value.type),
                // The printer requires a default value node, even an empty one.
                defaultValue: DefaultValueNode(value: null),
              ),
          ],
          selectionSet: SelectionSetNode(selections: selections),
        ),
      ],
    );

    final response = await execute(
      printNode(document),
      operationName: operationName,
      variables: {
        for (final MapEntry(:key, :value) in variables.entries)
          key: value.value,
      },
    );
    return getData(response);
  }
}

/// Parses a GraphQL type reference such as `[ID!]!`.
TypeNode parseTypeNode(String type) {
  var source = type.trim();
  final isNonNull = source.endsWith('!');
  if (isNonNull) {
    source = source.substring(0, source.length - 1).trimRight();
  }
  if (source.startsWith('[') && source.endsWith(']')) {
    return ListTypeNode(
      type: parseTypeNode(source.substring(1, source.length - 1)),
      isNonNull: isNonNull,
    );
  }
  if (!RegExp(r'^[_A-Za-z][_0-9A-Za-z]*$').hasMatch(source)) {
    throw FormatException('Invalid GraphQL type', type);
  }
  return NamedTypeNode(
    name: NameNode(value: source),
    isNonNull: isNonNull,
  );
}
