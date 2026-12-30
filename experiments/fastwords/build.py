"""Build build/FastWords.json, the CloudFormation template for the separate test stack.
The page and prompts ride inside the Lambda code, so the stack needs nothing from the live game."""
from pathlib import Path
import json,bz2,base64,sys
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'scripts'))
import personal
src=lambda n:personal.source('experiments/fastwords/'+n)  # your own names, kept outside the repository
print(personal.describe())
files={n:src(n) for n in ['page.html','words.txt']}
bundle='FILES='+json.dumps(files,ensure_ascii=False)+'\n'+src('server.py')
packed=base64.b85encode(bz2.compress(bundle.encode(),compresslevel=9)).decode()
code="import bz2,base64\nexec(bz2.decompress(base64.b85decode('"+packed+"')))"
R={}
def add(n,t,**props):
 R[n]=dict(Type='AWS::'+t,Properties=props)
 return {'Ref':n}
def arn(n):return {'Fn::GetAtt':[n,'Arn']}
def sub(v):return {'Fn::Sub':v}
def policy(**rules):return dict(Version='2012-10-17',Statement=[dict(Effect='Allow',**rules)])
table=add('Room','DynamoDB::Table',BillingMode='PAY_PER_REQUEST',KeySchema=[dict(AttributeName='id',KeyType='HASH')],AttributeDefinitions=[dict(AttributeName='id',AttributeType='S')])
add('Role','IAM::Role',AssumeRolePolicyDocument=policy(Principal=dict(Service='lambda.amazonaws.com'),Action='sts:AssumeRole'),
    ManagedPolicyArns=['arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole'],
    Policies=[dict(PolicyName='FastWordsRoom',PolicyDocument=policy(Action=['dynamodb:GetItem','dynamodb:PutItem','dynamodb:UpdateItem'],Resource=arn('Room')))])
key=dict(Type='String',NoEcho=True,AllowedPattern='[a-f0-9]{32}')
add('Game','Lambda::Function',Code=dict(ZipFile=code),Handler='index.handler',Runtime='python3.13',Timeout=10,MemorySize=256,Role=arn('Role'),
    Environment=dict(Variables=dict(TABLE=table,KEY_A={'Ref':'KeyA'},KEY_B={'Ref':'KeyB'})))
add('Logs','Logs::LogGroup',LogGroupName=sub('/aws/lambda/${Game}'),RetentionInDays=7)
api=add('Api','ApiGatewayV2::Api',ProtocolType='HTTP',Name='DrawathonFastWords')
add('Permission','Lambda::Permission',Action='lambda:InvokeFunction',FunctionName=arn('Game'),Principal='apigateway.amazonaws.com',
    SourceArn=sub('arn:${AWS::Partition}:execute-api:${AWS::Region}:${AWS::AccountId}:${Api}/*'))
add('Integration','ApiGatewayV2::Integration',ApiId=api,IntegrationType='AWS_PROXY',IntegrationUri=arn('Game'),PayloadFormatVersion='2.0')
add('Route','ApiGatewayV2::Route',ApiId=api,RouteKey='ANY /',Target=sub('integrations/${Integration}'))
add('Stage','ApiGatewayV2::Stage',ApiId=api,StageName='$default',AutoDeploy=True,DefaultRouteSettings=dict(ThrottlingBurstLimit=40,ThrottlingRateLimit=20))
R['Stage']['DependsOn']=['Route','Permission']
template=dict(AWSTemplateFormatVersion='2010-09-09',Description='Throwaway Fast Words test for Drawathon. Safe to delete.',
              Parameters=dict(KeyA=key,KeyB=key),Resources=R,Outputs=dict(URL=dict(Value={'Fn::GetAtt':['Api','ApiEndpoint']})))
out=root/'build'/'FastWords.json'
out.parent.mkdir(exist_ok=True)
out.write_text(json.dumps(template,separators=(',',':'),ensure_ascii=False))
size=out.stat().st_size
print('build/FastWords.json',size,'bytes')
if size>51200:raise ValueError('CloudFormation inline template exceeds 51,200 bytes')
