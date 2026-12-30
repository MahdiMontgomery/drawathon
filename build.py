from pathlib import Path
import json,bz2,base64,hashlib,sys,gzip,tempfile,subprocess
import os,personal
# personal.source applies your own names and private files, kept outside the repository. See personal.py.
print(personal.describe())
files={n:personal.source(n) for n in ['groups.txt','cards.json','words.txt','cats.js','exhibition.js','comedy.js','reserve.json','page.html']}
blob=json.dumps(files,ensure_ascii=False).encode()
content='assets:'+hashlib.sha256(blob).hexdigest()[:24]
if '--publish-assets' in sys.argv:
 table_name=subprocess.check_output(['aws','cloudformation','describe-stack-resource','--stack-name',os.environ.get('DRAWATHON_STACK','doubletake-duo'),'--logical-resource-id','Rooms','--query','StackResourceDetail.PhysicalResourceId','--output','text'],text=True).strip()
 with tempfile.NamedTemporaryFile(mode='w') as f:
  json.dump({'id':{'S':content},'data':{'S':'!'+base64.b64encode(gzip.compress(blob)).decode()}},f);f.flush()
  subprocess.run(['aws','dynamodb','put-item','--table-name',table_name,'--item','file://'+f.name],check=True)
bundle='\n'.join(personal.source(n) for n in ['judge.py','providers.py','content.py','keepsakes.py','studio.py','game.py'])
packed=base64.b85encode(bz2.compress(bundle.encode(),compresslevel=9)).decode()
code="import bz2,base64\nexec(bz2.decompress(base64.b85decode('"+packed+"')))"
R={}
def add(n,t,**props):
 R[n]=dict(Type='AWS::'+t,Properties=props)
 return {'Ref':n}
def arn(n):return {'Fn::GetAtt':[n,'Arn']}
table=add('Rooms','DynamoDB::Table',BillingMode='PAY_PER_REQUEST',KeySchema=[dict(AttributeName='id',KeyType='HASH')],AttributeDefinitions=[dict(AttributeName='id',AttributeType='S')],TimeToLiveSpecification=dict(AttributeName='expires',Enabled=True))
def policy(**rules):return dict(Version='2012-10-17',Statement=[dict(Effect='Allow',**rules)])
add('Role','IAM::Role',AssumeRolePolicyDocument=policy(Principal=dict(Service='lambda.amazonaws.com'),Action='sts:AssumeRole'),Policies=[dict(PolicyName='GameRooms',PolicyDocument=policy(Action=['dynamodb:GetItem','dynamodb:PutItem'],Resource=arn('Rooms')))])
profile='us.amazon.nova-2-lite-v1:0'
resources=[{'Fn::Sub':'arn:${AWS::Partition}:bedrock:${AWS::Region}:${AWS::AccountId}:inference-profile/'+profile}]
resources.extend({'Fn::Sub':'arn:${AWS::Partition}:bedrock:'+region+'::foundation-model/'+profile[3:]} for region in ('us-east-1','us-east-2','us-west-2'))
R['Role']['Properties']['Policies'].append(dict(PolicyName='DrawathonJudge',PolicyDocument=policy(Action='bedrock:InvokeModel',Resource=resources)))
params=[{'Fn::Sub':'arn:${AWS::Partition}:ssm:${AWS::Region}:${AWS::AccountId}:parameter/drawathon/'+k} for k in ['typhoon','gemini','langfuse']]
R['Role']['Properties']['Policies'].append(dict(PolicyName='ComedySettings',PolicyDocument=policy(Action='ssm:GetParameter',Resource=params)))
ws=add('Socket','ApiGatewayV2::Api',ProtocolType='WEBSOCKET',Name='DrawathonLive',RouteSelectionExpression='$request.body.op')
def sub(value):return {'Fn::Sub':value}
base='arn:${AWS::Partition}:execute-api:${AWS::Region}:${AWS::AccountId}:${Socket}'
R['Role']['Properties']['Policies'].append(dict(PolicyName='NotifyPlayers',PolicyDocument=policy(Action='execute-api:ManageConnections',Resource=sub(base+'/live/POST/@connections/*'))))
add('Game','Lambda::Function',Code=dict(ZipFile=code),Handler='index.handler',Runtime='python3.13',Timeout=20,MemorySize=512,Role=arn('Role'),Environment=dict(Variables=dict(AI_JUDGE='1',CONTENT=content,SOCKET=sub('wss://${Socket}.execute-api.${AWS::Region}.amazonaws.com/live'),TABLE=table,HOST_KEY={'Ref':'HostKey'})))
api=add('Api','ApiGatewayV2::Api',ProtocolType='HTTP',Name='Drawathon')
add('Permission','Lambda::Permission',Action='lambda:InvokeFunction',FunctionName=arn('Game'),Principal='apigateway.amazonaws.com',SourceArn={'Fn::Sub':'arn:${AWS::Partition}:execute-api:${AWS::Region}:${AWS::AccountId}:${Api}/*'})
add('Integration','ApiGatewayV2::Integration',ApiId=api,IntegrationType='AWS_PROXY',IntegrationUri=arn('Game'),PayloadFormatVersion='2.0')
add('Route','ApiGatewayV2::Route',ApiId=api,RouteKey='ANY /',Target={'Fn::Sub':'integrations/${Integration}'})
add('Stage','ApiGatewayV2::Stage',ApiId=api,StageName='$default',AutoDeploy=True,DefaultRouteSettings=dict(ThrottlingBurstLimit=18,ThrottlingRateLimit=10))
R['Stage']['DependsOn']=['Route','Permission']
add('SocketPermission','Lambda::Permission',Action='lambda:InvokeFunction',FunctionName=arn('Game'),Principal='apigateway.amazonaws.com',SourceArn=sub(base+'/live/*'))
add('SocketIntegration','ApiGatewayV2::Integration',ApiId=ws,IntegrationType='AWS_PROXY',IntegrationMethod='POST',IntegrationUri=sub('arn:${AWS::Partition}:apigateway:${AWS::Region}:lambda:path/2015-03-31/functions/${Game.Arn}/invocations'))
add('SocketRoute','ApiGatewayV2::Route',ApiId=ws,RouteKey='$default',Target=sub('integrations/${SocketIntegration}'))
add('LiveStage','ApiGatewayV2::Stage',ApiId=ws,StageName='live',AutoDeploy=True)
R['LiveStage']['DependsOn']=['SocketRoute','SocketPermission']
template=dict(AWSTemplateFormatVersion='2010-09-09',Parameters=dict(HostKey=dict(Type='String',NoEcho=True,AllowedPattern='[a-f0-9]{48}')),Resources=R,Outputs=dict(URL=dict(Value={'Fn::GetAtt':['Api','ApiEndpoint']})))
Path('Drawathon.json').write_text(json.dumps(template,separators=(',',':'),ensure_ascii=False))
if Path('Drawathon.json').stat().st_size>51200:
 raise ValueError('CloudFormation inline template exceeds 51,200 bytes')
