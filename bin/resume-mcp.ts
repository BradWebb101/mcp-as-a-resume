#!/usr/bin/env node
import * as cdk from 'aws-cdk-lib';
import { ResumeMcpStack } from '../lib/resume-mcp-stack';

const dotenv = require('dotenv');
dotenv.config();

const app = new cdk.App();
new ResumeMcpStack(app, 'ResumeMcpStack', {
env: {
    account: process.env.CDK_DEFAULT_ACCOUNT,
    region: 'us-east-1',
  },
  domainName: process.env.DOMAIN_NAME as string,
  hostedZoneId: process.env.HOSTED_ZONE_ID as string,
  githubUsername: process.env.GITHUB_USERNAME as string,
  mediumUsername: process.env.MEDIUM_USERNAME as string,
  recipientEmail: process.env.RECIPIENT_EMAIL as string,
  verifiedSenderEmail: process.env.VERIFIED_SENDER_EMAIL as string,
});