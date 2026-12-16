// Copyright 2026 Zeppelin Bend Pty Ltd
//
// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

import 'package:http/http.dart' as http;

/// Base exception.
sealed class GraphQLClientError implements Exception {}

/// The server responded with a non-2xx status code.
final class GraphQLClientHttpError extends GraphQLClientError {
  GraphQLClientHttpError(this.statusCode, this.response);

  final int statusCode;
  final http.Response response;

  @override
  String toString() => 'HTTP status code: $statusCode';
}

/// The response body was not a GraphQL response.
final class GraphQLClientInvalidResponseError extends GraphQLClientError {
  GraphQLClientInvalidResponseError(this.response);

  final http.Response response;

  @override
  String toString() => 'Invalid response format.';
}

/// One entry of a GraphQL response's `errors`.
final class GraphQLClientGraphQLError extends GraphQLClientError {
  GraphQLClientGraphQLError(
    this.message, {
    this.locations,
    this.path,
    this.extensions,
    this.original,
  });

  factory GraphQLClientGraphQLError.fromMap(Map<String, Object?> error) =>
      GraphQLClientGraphQLError(
        '${error['message']}',
        locations: switch (error['locations']) {
          final List<Object?> locations => [
            for (final location in locations)
              if (location is Map<String, Object?>)
                {
                  for (final MapEntry(:key, :value) in location.entries)
                    if (value is int) key: value,
                },
          ],
          _ => null,
        },
        path: switch (error['path']) {
          final List<Object?> path => [...path],
          _ => null,
        },
        extensions: switch (error['extensions']) {
          final Map<String, Object?> extensions => extensions,
          _ => null,
        },
        original: error,
      );

  final String message;
  final List<Map<String, int>>? locations;

  /// Response keys and list indices leading to the field that failed.
  final List<Object?>? path;
  final Map<String, Object?>? extensions;
  final Map<String, Object?>? original;

  @override
  String toString() => message;
}

/// A GraphQL response contained `errors`.
final class GraphQLClientGraphQLMultiError extends GraphQLClientError {
  GraphQLClientGraphQLMultiError(this.errors, {this.data});

  factory GraphQLClientGraphQLMultiError.fromErrorMaps(
    List<Object?> errors, {
    Map<String, Object?>? data,
  }) => GraphQLClientGraphQLMultiError([
    for (final error in errors)
      if (error is Map<String, Object?>)
        GraphQLClientGraphQLError.fromMap(error),
  ], data: data);

  final List<GraphQLClientGraphQLError> errors;
  final Map<String, Object?>? data;

  @override
  String toString() => errors.join('; ');
}
