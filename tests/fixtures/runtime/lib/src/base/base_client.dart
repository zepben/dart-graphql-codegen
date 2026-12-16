// Copyright 2026 Zeppelin Bend Pty Ltd
//
// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

import 'dart:convert';

import 'package:http/http.dart' as http;

import 'base_model.dart';
import 'exceptions.dart';

/// Sends GraphQL documents over HTTP.
class BaseClient {
  BaseClient(this.url, {Map<String, String>? headers, http.Client? httpClient})
    : headers = {...?headers},
      httpClient = httpClient ?? http.Client();

  final String url;

  /// Headers sent with every request.
  final Map<String, String> headers;

  final http.Client httpClient;

  Future<http.Response> execute(
    String query, {
    String? operationName,
    Map<String, Object?> variables = const {},
    Map<String, String> headers = const {},
  }) => httpClient.post(
    Uri.parse(url),
    headers: {'Content-Type': 'application/json', ...this.headers, ...headers},
    body: jsonEncode({
      'query': query,
      'operationName': operationName,
      'variables': encodeGraphQLValue(variables),
    }),
  );

  /// The `data` of a successful GraphQL response.
  Map<String, dynamic> getData(http.Response response) {
    final json = decodeResponse(response);
    if (!json.containsKey('data') && !json.containsKey('errors')) {
      throw GraphQLClientInvalidResponseError(response);
    }
    final data = switch (json['data']) {
      final Map<String, dynamic> data => data,
      _ => null,
    };
    throwOnErrors(json, data: data);
    if (data == null) {
      throw GraphQLClientInvalidResponseError(response);
    }
    return data;
  }

  /// Decodes a response body that must be a JSON object, checking the status code first.
  Map<String, dynamic> decodeResponse(http.Response response) {
    if (response.statusCode < 200 || response.statusCode >= 300) {
      throw GraphQLClientHttpError(response.statusCode, response);
    }
    try {
      if (jsonDecode(utf8.decode(response.bodyBytes))
          case final Map<String, dynamic> json) {
        return json;
      }
    } on FormatException {
      // Reported as an invalid response below.
    }
    throw GraphQLClientInvalidResponseError(response);
  }

  /// Throws a [GraphQLClientGraphQLMultiError] if [json] has any `errors`.
  void throwOnErrors(Map<String, dynamic> json, {Map<String, Object?>? data}) {
    if (json['errors'] case final List<Object?> errors when errors.isNotEmpty) {
      throw GraphQLClientGraphQLMultiError.fromErrorMaps(errors, data: data);
    }
  }

  void close() => httpClient.close();
}
