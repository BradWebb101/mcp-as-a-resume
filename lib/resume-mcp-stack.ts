import * as cdk from 'aws-cdk-lib';
import { Construct } from 'constructs';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as iam from 'aws-cdk-lib/aws-iam';


interface ResumeMcpStackProps extends cdk.StackProps {
  domainName: string;
  hostedZoneId: string;
  githubUsername: string;
  mediumUsername: string;
  recipientEmail: string;
  verifiedSenderEmail: string;
}

export class ResumeMcpStack extends cdk.Stack {
  constructor(scope: Construct, id: string, props: ResumeMcpStackProps) {
    super(scope, id, props);

    const { githubUsername, mediumUsername, recipientEmail, verifiedSenderEmail } = props;

    // Add a dynamo table with category as the index. 
    const mcpTable = new dynamodb.Table(this, 'McpResumeTable', {
      partitionKey: { name: 'category', type: dynamodb.AttributeType.STRING },
      billingMode: dynamodb.BillingMode.PROVISIONED,
      readCapacity: 1,
      writeCapacity: 1,
      removalPolicy: cdk.RemovalPolicy.DESTROY, 
    });

    // Create Lambda function using Docker
    const mcpLambda = new lambda.DockerImageFunction(this, 'McpLambda', {
      functionName: 'mcp-resume-server',
      code: lambda.DockerImageCode.fromImageAsset('lambda'),
      timeout: cdk.Duration.seconds(30),
      memorySize: 512,
      architecture: lambda.Architecture.ARM_64,
      environment: {
        TABLE_NAME: mcpTable.tableName,
        GITHUB_USERNAME: githubUsername,
        MEDIUM_USERNAME: mediumUsername,
        RECIPIENT_EMAIL: recipientEmail,
        VERIFIED_SENDER_EMAIL: verifiedSenderEmail,
      },
    });

    // Lambda function URL - NONE auth (CloudFront OAC with Lambda URLs has limitations)
    const functionUrl = mcpLambda.addFunctionUrl({
      authType: lambda.FunctionUrlAuthType.NONE,
      cors: {
        allowedOrigins: ['*'],
        allowedMethods: [lambda.HttpMethod.ALL],
        allowedHeaders: ['*'],
      },
    });

    // Grant Lambda read/write access to the table
    mcpTable.grantReadData(mcpLambda);

    // Grant Lambda permission to send emails via SES
    mcpLambda.addToRolePolicy(new iam.PolicyStatement({
      effect: iam.Effect.ALLOW,
      actions: ['ses:SendEmail', 'ses:SendRawEmail'],
      resources: ['*'],
    }));
   
   }
 }
