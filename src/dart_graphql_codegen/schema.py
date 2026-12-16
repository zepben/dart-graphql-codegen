#  Copyright 2026 Zeppelin Bend Pty Ltd
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at https://mozilla.org/MPL/2.0/.

import json
from pathlib import Path

import httpx
from graphql import GraphQLSchema, build_client_schema, build_schema, get_introspection_query

from dart_graphql_codegen.config import Config


def load_schema(config: Config) -> GraphQLSchema:
    if config.schema_path is not None:
        return schema_from_path(config.schema_path)
    return schema_from_url(config.remote_schema_url, config.headers)


def schema_from_path(path: Path) -> GraphQLSchema:
    text = path.read_text()
    if path.suffix == ".json":
        return _from_introspection(json.loads(text))
    return build_schema(text)


def schema_from_url(url: str, headers: dict[str, str]) -> GraphQLSchema:
    # Matches ariadne-codegen's introspection_descriptions / introspection_input_value_deprecations.
    query = get_introspection_query(descriptions=True, input_value_deprecation=True)
    response = httpx.post(url, json={"query": query}, headers=headers, timeout=60)
    response.raise_for_status()
    return _from_introspection(response.json())


def _from_introspection(document: dict) -> GraphQLSchema:
    if "errors" in document and document["errors"]:
        raise ValueError(f"Introspection failed: {document['errors']}")
    return build_client_schema(document.get("data", document))
