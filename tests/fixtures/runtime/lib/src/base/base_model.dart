// Copyright 2026 Zeppelin Bend Pty Ltd
//
// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

/// A GraphQL input object. Generated subclasses leave `null` fields out of [toJson].
abstract class GraphQLInput {
  const GraphQLInput();

  Map<String, Object?> toJson();
}

/// A GraphQL enum value; [value] is its name in the schema.
abstract interface class GraphQLEnum {
  String get value;
}

/// Converts [value] to something `jsonEncode` accepts, recursing into lists and maps.
Object? encodeGraphQLValue(Object? value) => switch (value) {
  GraphQLInput() => value.toJson(),
  GraphQLEnum() => value.value,
  DateTime() => value.toIso8601String(),
  Iterable<Object?>() => [for (final item in value) encodeGraphQLValue(item)],
  Map<Object?, Object?>() => {
    for (final MapEntry(:key, value: item) in value.entries)
      '$key': encodeGraphQLValue(item),
  },
  _ => value,
};
