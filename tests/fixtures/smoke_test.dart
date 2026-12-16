// Copied into a copy of fixtures/runtime by test_generate.py and run against code generated from
// fixtures/schema.graphql.

import 'dart:convert';

import 'package:gql/ast.dart' show FieldNode;
import 'package:graphql_runtime/graphql_runtime.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:test/test.dart';

void main() {
  late Map<String, dynamic> body;
  final client = Client(
    'https://example.test/api/graphql',
    httpClient: MockClient((request) async {
      body = jsonDecode(request.body) as Map<String, dynamic>;
      return http.Response('{"data": {}}', 200);
    }),
  );

  Future<void> run(List<GraphQLField> fields, [OperationType type = OperationType.query]) =>
      client.executeCustomOperation(fields, operationType: type, operationName: 'Op');

  tearDownAll(client.close);

  test('escaped Dart names select the original GraphQL names', () async {
    await run([
      Query.parent('p1').fields([
        ParentFields.alias$,
        ParentFields.fields$,
        ParentFields.hashCode$,
        ParentFields.fieldName$,
        ParentFields.children(keyword: Keyword.in$).fields([ChildFields.id]),
        ParentFields.search(const Filter(size: 1, in$: ['a'], toJson$: true)).on('Child', [ChildFields.id]),
        ParentFields.node().fields([NodeInterface.id]).on('Child', [ChildFields.data(serialization: Keyword.name$)]),
      ]),
    ]);

    expect(
      body['query'],
      'query Op(\$id_0: ID!, \$keyword_0: Keyword, \$filter_0: Filter!, \$serialization_0: Keyword) {\n'
      '  parent(id: \$id_0) {\n'
      '    alias\n'
      '    fields\n'
      '    hashCode\n'
      '    fieldName\n'
      '    children(keyword: \$keyword_0) {\n'
      '      id\n'
      '    }\n'
      '    search(filter: \$filter_0) {\n'
      '      ... on Child {\n'
      '        id\n'
      '      }\n'
      '    }\n'
      '    node {\n'
      '      id\n'
      '      ... on Child {\n'
      '        data(serialization: \$serialization_0)\n'
      '      }\n'
      '    }\n'
      '  }\n'
      '}',
    );
    expect(body['variables'], {
      'id_0': 'p1',
      'keyword_0': 'IN',
      'filter_0': {'in': ['a'], 'toJson': true, 'size': 1},
      'serialization_0': 'NAME',
    });
  });

  test('root fields named like Object members, optional and defaulted arguments', () async {
    await run([Query.toString$()]);
    expect(body['query'], 'query Op {\n  toString\n}');

    await run([Query.parents(['a']).fields([ParentFields.id])]);
    expect(body['variables'], {
      'ids_0': ['a'],
    });

    await run([
      Mutation.delete(['a']),
      Mutation.update(const Filter(size: 2), in$: Keyword.new$).fields([ParentFields.id]),
    ], OperationType.mutation);
    expect(body['query'], startsWith('mutation Op('));
    expect(body['variables'], {
      'ids_0': ['a'],
      'filter_1': {'size': 2},
      'in_1': 'NEW',
    });
  });

  test('root builders are queries over their own selection type', () {
    final GraphQLQuery<ParentGraphQLField> parent = Query.parent('p1');
    final GraphQLQuery<Never> count = Query.count();

    expect(parent.fields([ParentFields.id]).toAst(0).selectionSet!.selections, hasLength(1));
    expect(count.fields(const []), same(count));
  });

  test('allFields cuts cycles and skips fields with required arguments', () {
    String names(List<GraphQLField> fields) => fields.map((f) => f.fieldName).join(',');

    final parent = ParentFields.allFields();
    expect(names(parent), 'id,alias,fields,hashCode,fieldName,child,children,node');

    final child = parent.whereType<ChildFields>().first;
    // id, data, old, selectAll - not parent (cycle) or required (required argument)
    expect(child.toAst(0).selectionSet!.selections, hasLength(4));
    expect(ChildFields.selectAll$.fieldName, 'selectAll');
  });

  test('allFields maxDepth limits nesting', () {
    String names(List<GraphQLField> fields) => fields.map((f) => f.fieldName).join(',');

    expect(names(ParentFields.allFields(maxDepth: 0)), 'id,alias,fields,hashCode,fieldName');

    final oneLevel = ParentFields.allFields(maxDepth: 1);
    expect(names(oneLevel), 'id,alias,fields,hashCode,fieldName,child,children,node');
    final child = oneLevel.whereType<ChildFields>().first.toAst(0);
    expect(child.selectionSet!.selections.every((s) => s is FieldNode && s.selectionSet == null), isTrue);
  });

  test('enums and inputs', () {
    expect(Keyword.fromValue('TAP_OPTIMIZATION'), Keyword.tapOptimization);
    expect(Keyword.values, hasLength(7));
    expect(() => Keyword.fromValue('MISSING'), throwsArgumentError);
    expect(const Empty().toJson(), isEmpty);
    expect(const Filter(size: 3, nested: Filter(size: 4, keyword: Keyword.values$)).toJson(), {
      'nested': {'keyword': 'VALUES', 'size': 4},
      'size': 3,
    });
  });
}
