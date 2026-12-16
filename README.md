# Dart GraphQL Codegen #

Generates Dart query builders from a GraphQL schema, in the style of
[ariadne-codegen](https://github.com/mirumee/ariadne-codegen)'s custom operations. It is shared by the Zepben Dart
GraphQL clients:

* [eas-client-dart](https://github.com/zepben/eas-client-dart) (Evolve App Server)
* [ewb-graphql-dart](https://github.com/zepben/ewb-graphql-dart) (Energy Workbench Server)

The generator only writes the schema-dependent code. Each client commits the base library it compiles against
(`lib/src/base/`: `GraphQLField`, `GraphQLQuery`, `Client`, ...). `tests/fixtures/runtime` holds a copy of that base
library; keep it in step with the clients.

# Usage #

```shell
pip install "dart-graphql-codegen @ git+https://github.com/zepben/dart-graphql-codegen"
dart-graphql-codegen --config codegen.toml
```

`codegen.toml`:

```toml
[tool.dart-graphql-codegen]
remote_schema_url = "http://server:7654/api/graphql"  # or schema_path = "schema.graphql" (SDL or introspection JSON)
target_path = "lib/src/generated"
base_import = "package:my_client/src/base"            # where the committed base library lives
reserved_type_names = ["MyClient"]                    # names declared next to the generated code
format = true                                         # run `dart format` on the output if dart is on PATH
license_header = """
Copyright {year} ...
"""

[tool.dart-graphql-codegen.scalars]                   # custom scalars default to Object
Long = "int"
```

`--schema-path`, `--remote-schema-url` and `--target-path` override the config.

# What it generates #

| File | Contents |
|---|---|
| `enums.dart` | An enhanced `enum` per GraphQL enum, implementing `GraphQLEnum` |
| `input_types.dart` | A `GraphQLInput` per input object; `toJson` leaves out null fields |
| `custom_typing_fields.dart` | `<Type>GraphQLField`: a field selectable on `<Type>` |
| `custom_fields.dart` | `<Type>Fields` / `<Type>Interface` / `<Type>Union` builders with a static member per field, `allFields()`, and `on(...)` for abstract types |
| `custom_queries.dart`, `custom_mutations.dart` | `Query` and `Mutation` entry points |

Names are lowerCamelCase. Names that are Dart reserved words or clash with inherited members get a `$` suffix; names
that would still collide fail generation rather than producing code that doesn't compile. Subscriptions are skipped.

# Development #

```shell
pip install -e '.[test]'
pytest
```

The tests generate code from `tests/fixtures/schema.graphql` into a copy of `tests/fixtures/runtime`, then run
`dart analyze` and `tests/fixtures/smoke_test.dart`. They need `dart` on PATH and are skipped without it.
