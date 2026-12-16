// Copyright 2026 Zeppelin Bend Pty Ltd
//
// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

/// Test harness library: the base runtime plus whatever the generator wrote to src/generated.
library;

export 'package:gql/ast.dart' show OperationType;

export 'src/base/base_model.dart';
export 'src/base/base_operation.dart';
export 'src/base/client.dart';
export 'src/base/exceptions.dart';
export 'src/generated/custom_fields.dart';
export 'src/generated/custom_mutations.dart';
export 'src/generated/custom_queries.dart';
export 'src/generated/custom_typing_fields.dart';
export 'src/generated/enums.dart';
export 'src/generated/input_types.dart';
