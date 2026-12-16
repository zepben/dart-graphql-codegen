// Copyright 2026 Zeppelin Bend Pty Ltd
//
// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

import 'package:gql/ast.dart';

/// The GraphQL type and value of an argument passed to a field.
final class GraphQLArgument {
  const GraphQLArgument(this.type, this.value);

  /// The GraphQL type of the argument, e.g. `[ID!]!`.
  final String type;

  final Object? value;
}

/// A variable collected from a field's arguments when the field is converted to AST.
typedef FormattedVariable = ({String name, String type, Object? value});

/// A field in a GraphQL selection set.
///
/// Arguments with a `null` value are dropped, so the server applies its own default.
class GraphQLField {
  GraphQLField(
    this.fieldName, {
    Map<String, GraphQLArgument> arguments = const {},
  }) : _arguments = {
         for (final MapEntry(:key, :value) in arguments.entries)
           if (value.value != null) key: value,
       };

  final String fieldName;
  final Map<String, GraphQLArgument> _arguments;
  final List<GraphQLField> _subfields = [];
  final Map<String, List<GraphQLField>> _inlineFragments = {};
  String? _alias;
  Map<String, FormattedVariable> _formattedVariables = {};

  /// Sets the response key for this field.
  GraphQLField alias(String alias) {
    _alias = alias;
    return this;
  }

  /// Converts this field to AST. Variables are named `<argument>_<index>`, with a counter
  /// appended if that name is already in [usedNames].
  FieldNode toAst(int index, [Set<String>? usedNames]) {
    final used = usedNames ?? <String>{};
    _formattedVariables = {
      for (final MapEntry(:key, :value) in _arguments.entries)
        _uniqueName(index, key, used): (
          name: key,
          type: value.type,
          value: value.value,
        ),
    };

    final selections = <SelectionNode>[
      for (final subfield in _subfields) subfield.toAst(index, used),
      for (final MapEntry(key: typeName, value: subfields)
          in _inlineFragments.entries)
        InlineFragmentNode(
          typeCondition: TypeConditionNode(
            on: NamedTypeNode(name: NameNode(value: typeName)),
          ),
          selectionSet: SelectionSetNode(
            selections: [
              for (final subfield in subfields) subfield.toAst(index, used),
            ],
          ),
        ),
    ];

    final alias = _alias;
    return FieldNode(
      alias: alias == null ? null : NameNode(value: alias),
      name: NameNode(value: fieldName),
      arguments: [
        for (final MapEntry(key: variable, value: argument)
            in _formattedVariables.entries)
          ArgumentNode(
            name: NameNode(value: argument.name),
            value: VariableNode(name: NameNode(value: variable)),
          ),
      ],
      selectionSet: selections.isEmpty
          ? null
          : SelectionSetNode(selections: selections),
    );
  }

  /// The variables of this field and everything selected under it, keyed by variable name.
  /// Only populated once [toAst] has been called.
  Map<String, FormattedVariable> getFormattedVariables() => {
    ..._formattedVariables,
    for (final subfield in _subfields) ...subfield.getFormattedVariables(),
    for (final subfields in _inlineFragments.values)
      for (final subfield in subfields) ...subfield.getFormattedVariables(),
  };

  static String _uniqueName(int index, String name, Set<String> usedNames) {
    final base = '${name}_$index';
    var unique = base;
    for (var counter = 1; usedNames.contains(unique); counter++) {
      unique = '${base}_$counter';
    }
    usedNames.add(unique);
    return unique;
  }
}

/// A root field that `EasClient.query` accepts, together with the fields of type [S] to select on it.
abstract interface class GraphQLQuery<S extends GraphQLField>
    implements GraphQLField {
  GraphQLField fields(List<S> subfields);
}

/// A field whose type is a scalar or enum, as returned by members of `Query` and `Mutation`.
/// It has no subfields to select.
class GraphQLLeafField extends GraphQLField implements GraphQLQuery<Never> {
  GraphQLLeafField(super.fieldName, {super.arguments});

  @override
  GraphQLLeafField fields(List<Never> subfields) => this;

  @override
  GraphQLLeafField alias(String alias) {
    super.alias(alias);
    return this;
  }
}

/// A field of an object type; [S] is the type of the fields that can be selected on it.
abstract class GraphQLObjectField<S extends GraphQLField> extends GraphQLField
    implements GraphQLQuery<S> {
  GraphQLObjectField(super.fieldName, {super.arguments});

  /// Adds [subfields] to the selection on this field.
  @override
  GraphQLObjectField<S> fields(List<S> subfields) {
    _subfields.addAll(subfields);
    return this;
  }
}

/// [field] selecting [subfields], or nothing if [subfields] is empty, since selecting nothing on an
/// object field is invalid. Used by generated `allFields`.
List<F> selectAll<F extends GraphQLObjectField<S>, S extends GraphQLField>(F field, List<S> subfields) =>
    subfields.isEmpty ? [] : [field..fields(subfields)];

/// A field of an interface or union type, which can also select fields of concrete types.
abstract class GraphQLAbstractField<S extends GraphQLField>
    extends GraphQLObjectField<S> {
  GraphQLAbstractField(super.fieldName, {super.arguments});

  /// Selects [subfields] when the value is of type [typeName], via an inline fragment.
  GraphQLAbstractField<S> on(String typeName, List<GraphQLField> subfields) {
    _inlineFragments[typeName] = [...subfields];
    return this;
  }
}
