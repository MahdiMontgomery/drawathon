#!/usr/bin/env python3
"""Build the CloudFormation template that is the whole deployment.

  python3 scripts/build.py                    write build/Drawathon.json
  python3 scripts/build.py --publish-assets   also store the page and prompts in the stack's table

The function's code is the six modules in server/ joined into one file, compressed and
written into the template itself, so deploying needs no bucket and no upload step.
CloudFormation accepts at most 51,200 bytes for a template passed that way, so the large
text (the page, the prompts and the jokes) is kept out of it: it goes into the stack's
table as one item named after a hash of its content, and the function is given that name.
A change to the page therefore changes the name, and the code and the page it serves
cannot drift apart.
"""
import argparse
import base64
import bz2
import gzip
import hashlib
import json
import os
import subprocess
import tempfile
from pathlib import Path

import personal

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'build' / 'Drawathon.json'
TEMPLATE_LIMIT = 51200
STACK = os.environ.get('DRAWATHON_STACK', 'doubletake-duo')
MODEL = 'amazon.nova-2-lite-v1:0'
MODEL_REGIONS = ('us-east-1', 'us-east-2', 'us-west-2')   # where the US inference profile may route a request
PARAMETERS = ('typhoon', 'gemini', 'langfuse')            # optional provider keys under /drawathon/

# The function's modules, in the order they are joined. Later ones use names the earlier ones define.
SERVER = ['judge.py', 'providers.py', 'content.py', 'keepsakes.py', 'studio.py', 'game.py']

# What the function reads when it starts: the name it asks for, and where that file lives here.
ASSETS = {
    'groups.txt': 'content/groups.txt',
    'cards.json': 'content/cards.json',
    'words.txt': 'content/words.txt',
    'cats.js': 'web/cats.js',
    'exhibition.js': 'web/exhibition.js',
    'comedy.js': 'web/comedy.js',
    'reserve.json': 'content/reserve.json',
    'page.html': 'web/page.html',
}


def assets():
    """The page, prompts and jokes as one blob, and the name it is stored under."""
    blob = json.dumps({name: personal.source(path) for name, path in ASSETS.items()}, ensure_ascii=False).encode()
    return blob, 'assets:' + hashlib.sha256(blob).hexdigest()[:24]


def function_code():
    """The server modules as one self-unpacking source file, small enough to sit inside the template."""
    bundle = '\n'.join(personal.source('server/' + name) for name in SERVER)
    packed = base64.b85encode(bz2.compress(bundle.encode(), compresslevel=9)).decode()
    return "import bz2,base64\nexec(bz2.decompress(base64.b85decode('" + packed + "')))"


def ref(name):
    return {'Ref': name}


def arn(name):
    return {'Fn::GetAtt': [name, 'Arn']}


def sub(text):
    return {'Fn::Sub': text}


def allow(**rules):
    return {'Version': '2012-10-17', 'Statement': [{'Effect': 'Allow', **rules}]}


def resource(kind, depends_on=None, **properties):
    made = {'Type': 'AWS::' + kind, 'Properties': properties}
    if depends_on:
        made['DependsOn'] = depends_on
    return made


def template(code, content):
    """The stack: one table, one function with a narrow role, an HTTP API and a WebSocket API."""
    here = 'arn:${AWS::Partition}:%s:${AWS::Region}:${AWS::AccountId}:'
    socket = here % 'execute-api' + '${Socket}'
    invoke = {'Action': 'lambda:InvokeFunction', 'FunctionName': arn('Game'), 'Principal': 'apigateway.amazonaws.com'}

    # The function may touch this table, this model, these three parameters and this socket. Nothing else,
    # and no log group: it cannot write to CloudWatch.
    role = resource(
        'IAM::Role',
        AssumeRolePolicyDocument=allow(Principal={'Service': 'lambda.amazonaws.com'}, Action='sts:AssumeRole'),
        Policies=[
            {'PolicyName': 'GameRooms', 'PolicyDocument': allow(
                Action=['dynamodb:GetItem', 'dynamodb:PutItem'], Resource=arn('Rooms'))},
            {'PolicyName': 'DrawathonJudge', 'PolicyDocument': allow(
                Action='bedrock:InvokeModel',
                Resource=[sub(here % 'bedrock' + 'inference-profile/us.' + MODEL)]
                + [sub('arn:${AWS::Partition}:bedrock:' + region + '::foundation-model/' + MODEL)
                   for region in MODEL_REGIONS])},
            {'PolicyName': 'ComedySettings', 'PolicyDocument': allow(
                Action='ssm:GetParameter',
                Resource=[sub(here % 'ssm' + 'parameter/drawathon/' + name) for name in PARAMETERS])},
            {'PolicyName': 'NotifyPlayers', 'PolicyDocument': allow(
                Action='execute-api:ManageConnections', Resource=sub(socket + '/live/POST/@connections/*'))},
        ])

    function = resource(
        'Lambda::Function',
        Code={'ZipFile': code}, Handler='index.handler', Runtime='python3.13', Timeout=20, MemorySize=512,
        Role=arn('Role'),
        Environment={'Variables': {
            'AI_JUDGE': '1',
            'CONTENT': content,
            'SOCKET': sub('wss://${Socket}.execute-api.${AWS::Region}.amazonaws.com/live'),
            'TABLE': ref('Rooms'),
            'HOST_KEY': ref('HostKey'),
        }})

    resources = {
        'Rooms': resource(
            'DynamoDB::Table',
            BillingMode='PAY_PER_REQUEST',
            KeySchema=[{'AttributeName': 'id', 'KeyType': 'HASH'}],
            AttributeDefinitions=[{'AttributeName': 'id', 'AttributeType': 'S'}],
            TimeToLiveSpecification={'AttributeName': 'expires', 'Enabled': True}),
        'Role': role,
        'Socket': resource(
            'ApiGatewayV2::Api',
            ProtocolType='WEBSOCKET', Name='DrawathonLive', RouteSelectionExpression='$request.body.op'),
        'Game': function,

        # The HTTP API serves the page and takes every action a player makes.
        'Api': resource('ApiGatewayV2::Api', ProtocolType='HTTP', Name='Drawathon'),
        'Permission': resource('Lambda::Permission', **invoke, SourceArn=sub(here % 'execute-api' + '${Api}/*')),
        'Integration': resource(
            'ApiGatewayV2::Integration',
            ApiId=ref('Api'), IntegrationType='AWS_PROXY', IntegrationUri=arn('Game'), PayloadFormatVersion='2.0'),
        'Route': resource(
            'ApiGatewayV2::Route', ApiId=ref('Api'), RouteKey='ANY /', Target=sub('integrations/${Integration}')),
        'Stage': resource(
            'ApiGatewayV2::Stage', depends_on=['Route', 'Permission'],
            ApiId=ref('Api'), StageName='$default', AutoDeploy=True,
            DefaultRouteSettings={'ThrottlingBurstLimit': 18, 'ThrottlingRateLimit': 10}),

        # The WebSocket API only tells each phone that something has changed.
        'SocketPermission': resource('Lambda::Permission', **invoke, SourceArn=sub(socket + '/live/*')),
        'SocketIntegration': resource(
            'ApiGatewayV2::Integration',
            ApiId=ref('Socket'), IntegrationType='AWS_PROXY', IntegrationMethod='POST',
            IntegrationUri=sub('arn:${AWS::Partition}:apigateway:${AWS::Region}:lambda:path/2015-03-31'
                               '/functions/${Game.Arn}/invocations')),
        'SocketRoute': resource(
            'ApiGatewayV2::Route',
            ApiId=ref('Socket'), RouteKey='$default', Target=sub('integrations/${SocketIntegration}')),
        'LiveStage': resource(
            'ApiGatewayV2::Stage', depends_on=['SocketRoute', 'SocketPermission'],
            ApiId=ref('Socket'), StageName='live', AutoDeploy=True),
    }
    return {
        'AWSTemplateFormatVersion': '2010-09-09',
        'Parameters': {'HostKey': {'Type': 'String', 'NoEcho': True, 'AllowedPattern': '[a-f0-9]{48}'}},
        'Resources': resources,
        'Outputs': {'URL': {'Value': {'Fn::GetAtt': ['Api', 'ApiEndpoint']}}},
    }


def write_template(path=OUT, content=None):
    """Write the template and return its size in bytes. Refuses one that CloudFormation would reject."""
    text = json.dumps(template(function_code(), content or assets()[1]), separators=(',', ':'), ensure_ascii=False)
    size = len(text.encode())
    if size > TEMPLATE_LIMIT:
        raise ValueError(f'The template is {size:,} bytes. CloudFormation takes at most {TEMPLATE_LIMIT:,} inline.')
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')
    return size


def publish_assets(blob, content, stack=STACK):
    """Store the page, prompts and jokes in the stack's table, under the name the function will ask for."""
    table = subprocess.check_output(
        ['aws', 'cloudformation', 'describe-stack-resource', '--stack-name', stack,
         '--logical-resource-id', 'Rooms', '--query', 'StackResourceDetail.PhysicalResourceId', '--output', 'text'],
        text=True).strip()
    item = {'id': {'S': content}, 'data': {'S': '!' + base64.b64encode(gzip.compress(blob)).decode()}}
    with tempfile.NamedTemporaryFile(mode='w') as file:
        json.dump(item, file)
        file.flush()
        subprocess.run(['aws', 'dynamodb', 'put-item', '--table-name', table, '--item', 'file://' + file.name],
                       check=True)


def stage(dest=None):
    """Lay the game out the way the deployed function sees it: modules and data side by side in one folder."""
    return personal.stage({**{name: 'server/' + name for name in SERVER}, **ASSETS}, dest)


def main():
    parser = argparse.ArgumentParser(description='Build the CloudFormation template for Drawathon.')
    parser.add_argument('--publish-assets', action='store_true',
                        help="also store the page and prompts in the deployed stack's table (needs the AWS CLI)")
    args = parser.parse_args()
    print(personal.describe())
    blob, content = assets()
    if args.publish_assets:
        publish_assets(blob, content)
    size = write_template(OUT, content)
    print(f'Wrote {OUT.relative_to(ROOT)}: {size:,} of {TEMPLATE_LIMIT:,} bytes.')


if __name__ == '__main__':
    main()
