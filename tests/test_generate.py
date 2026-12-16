#  Copyright 2026 Zeppelin Bend Pty Ltd
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at https://mozilla.org/MPL/2.0/.

import shutil
import subprocess
from pathlib import Path

import pytest
from graphql import build_schema

from dart_graphql_codegen.config import Config, load_config
from dart_graphql_codegen.main import generate
from dart_graphql_codegen.naming import dart_string, lower_camel, member_name
from dart_graphql_codegen.package import generate_package
from dart_graphql_codegen.schema import schema_from_path

FIXTURES = Path(__file__).parent / "fixtures"
RUNTIME = FIXTURES / "runtime"
BASE_IMPORT = "package:graphql_runtime/src/base"


def _config(tmp_path: Path, **kwargs) -> Config:
    return Config(
        root=tmp_path,
        target_path=tmp_path / "lib/src/generated",
        base_import=BASE_IMPORT,
        schema_path=FIXTURES / "schema.graphql",
        **kwargs,
    )


@pytest.mark.parametrize(
    ("graphql_name", "dart_name"),
    [
        ("TAP_OPTIMIZATION", "tapOptimization"),
        ("NON_PII", "nonPii"),
        ("NMI", "nmi"),
        ("mRID", "mRID"),
        ("customerMrid", "customerMrid"),
        ("sub_geographical_regions", "subGeographicalRegions"),
        ("__typename", "typename"),
    ],
)
def test_lower_camel(graphql_name, dart_name):
    assert lower_camel(graphql_name) == dart_name


def test_member_names_avoid_reserved_words_and_inherited_members():
    assert member_name("IN") == "in$"
    assert member_name("alias", {"alias"}) == "alias$"
    assert member_name("name") == "name"


def test_dart_string_escapes_interpolation_and_quotes():
    assert dart_string("it's $5\n") == r"'it\'s \$5\n'"


def test_generated_files_and_header(tmp_path):
    files = generate_package(schema_from_path(FIXTURES / "schema.graphql"), _config(tmp_path, license_header="Licence {year}"))

    assert sorted(files) == [
        "custom_fields.dart",
        "custom_mutations.dart",
        "custom_queries.dart",
        "custom_typing_fields.dart",
        "enums.dart",
        "input_types.dart",
    ]
    assert files["enums.dart"].startswith("// Licence 20")
    assert "@Deprecated('Use \\'NEW\\' instead, costs \\$0')" in files["enums.dart"]
    # Child is selectable on Parent, so its builder is a ParentGraphQLField.
    assert "class ChildFields extends GraphQLObjectField<ChildGraphQLField> implements ParentGraphQLField {" in files[
        "custom_fields.dart"
    ]
    assert "class SearchResultUnion extends GraphQLAbstractField<SearchResultGraphQLField>" in files["custom_fields.dart"]
    assert "import 'custom_fields.dart';" in files["custom_queries.dart"]
    assert "import 'enums.dart';" not in files["custom_typing_fields.dart"]


@pytest.mark.parametrize(
    ("sdl", "message"),
    [
        ("type Query { foo_bar: Int, fooBar: Int }", "both map to Dart name 'fooBar'"),
        ("type Query { a: Foo } type Foo { b: Int } input FooFields { c: Int }", "duplicate Dart names: FooFields"),
        ("type Query { a: Int } input GraphQLInput { b: Int }", "clash with reserved Dart type names: GraphQLInput"),
    ],
)
def test_name_clashes_are_reported(tmp_path, sdl, message):
    with pytest.raises(ValueError, match=message):
        generate_package(build_schema(sdl), _config(tmp_path))


def test_load_config_resolves_paths(tmp_path):
    path = tmp_path / "codegen.toml"
    path.write_text(
        '[tool.dart-graphql-codegen]\nremote_schema_url = "http://eas/api/graphql"\n'
        'target_path = "lib/out"\nbase_import = "package:x/base/"\n[tool.dart-graphql-codegen.scalars]\nLong = "int"\n'
    )

    config = load_config(path, schema_path="schema.graphql")

    assert config.target_path == tmp_path / "lib/out"
    assert config.schema_path == tmp_path / "schema.graphql"
    assert config.remote_schema_url is None
    assert config.base_import == "package:x/base"
    assert config.scalars == {"Long": "int"}


def test_all_fields_max_depth_sets_the_default(tmp_path):
    schema = schema_from_path(FIXTURES / "schema.graphql")

    unlimited = generate_package(schema, _config(tmp_path))["custom_fields.dart"]
    limited = generate_package(schema, _config(tmp_path, all_fields_max_depth=2))["custom_fields.dart"]

    assert "allFields({int? maxDepth, Set<String> visited = const {}})" in unlimited
    assert "allFields({int? maxDepth = 2, Set<String> visited = const {}})" in limited


def test_reserved_type_names_are_enforced(tmp_path):
    schema = build_schema("type Query { a: EasClient } type EasClient { b: Int }")

    generate_package(schema, _config(tmp_path))
    with pytest.raises(ValueError, match="reserved Dart type names: EasClientFields"):
        generate_package(schema, _config(tmp_path, reserved_type_names=("EasClientFields",)))


@pytest.mark.skipif(shutil.which("dart") is None, reason="dart is not installed")
def test_generated_package_analyzes_and_runs(tmp_path):
    """Generate into a copy of the package, then require a clean analysis and a passing smoke test."""
    package = tmp_path / "graphql_runtime"
    shutil.copytree(RUNTIME, package, ignore=shutil.ignore_patterns(".dart_tool", "pubspec.lock", "generated"))
    (package / "test").mkdir()
    shutil.copy(FIXTURES / "smoke_test.dart", package / "test/smoke_test.dart")

    generate(
        Config(
            root=package,
            target_path=package / "lib/src/generated",
            base_import=BASE_IMPORT,
            schema_path=FIXTURES / "schema.graphql",
            scalars={"Long": "int"},
        )
    )

    def dart(*args: str) -> None:
        result = subprocess.run(["dart", *args], cwd=package, capture_output=True, text=True)
        assert result.returncode == 0, f"dart {' '.join(args)}\n{result.stdout}\n{result.stderr}"

    dart("pub", "get")
    dart("analyze", "--fatal-infos")
    dart("test")
