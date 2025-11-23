from awslabs.mcp_lambda_handler import MCPLambdaHandler
import json
import boto3
import os
import requests
import xml.etree.ElementTree as ET
import urllib.request
import urllib.parse

mcp = MCPLambdaHandler(
    name="brads-resume-mcp",
    version="1.0.0",
)

# Initialize DynamoDB
dynamodb = boto3.resource('dynamodb')
table_name = os.environ.get('TABLE_NAME')
table = dynamodb.Table(table_name)

# Initialize SES client for sending emails
ses_client = boto3.client('ses', region_name='eu-west-1')

@mcp.tool()
def get_contact_info() -> str:
    """Get stored contact information for Brad, such as email, linkedin, github, etc."""
    try:
        response = table.get_item(
            Key={'category': 'contact'}
        )
        
        if 'Item' in response:
            return json.dumps(response['Item'], indent=2)
        else:
            return json.dumps({
                'error': 'No contact info found',
                'suggestion': 'Contact info needs to be added to DynamoDB first'
            }, indent=2)
            
    except Exception as e:
        return json.dumps({'error': str(e)}, indent=2)

@mcp.tool()
def get_articles() -> str:
    """Search for Brad's Medium articles using Medium API."""
    try:
        medium_username = os.getenv('MEDIUM_USERNAME')
        # Medium RSS feed URL format
        rss_url = f"https://medium.com/feed/@{medium_username}"
        
        # Use Medium's RSS feed to get articles
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        
        response = requests.get(rss_url, headers=headers)
        response.raise_for_status()  # Raise error for bad status codes
        rss_data = response.text
        
        # Parse RSS XML
        root = ET.fromstring(rss_data)
        articles = []
        
        # Find all item elements (articles)
        for item in root.findall('.//item'):
            title = item.find('title')
            link = item.find('link')
            pub_date = item.find('pubDate')
            description = item.find('description')
            
            if title is not None and link is not None:
                articles.append({
                    'title': title.text,
                    'url': link.text,
                    'published': pub_date.text if pub_date is not None else '',
                    'description': description.text if description is not None else ''
                })
        
        return json.dumps({
            'author': medium_username,
            'articles': articles,
            'total_articles': len(articles)
        }, indent=2)
        
    except Exception as e:
        return json.dumps({'error': str(e)}, indent=2)

@mcp.tool()
def get_skillset() -> str:
    """Get Brad's skillset from DynamoDB."""
    try:
        response = table.get_item(
            Key={'category': 'skillset'}
        )
        
        if 'Item' in response:
            return json.dumps(response['Item'], indent=2)
        else:
            return json.dumps({
                'error': 'No skillset data found',
            }, indent=2)
            
    except Exception as e:
        return json.dumps({'error': str(e)}, indent=2)

@mcp.tool()
def get_github_repos() -> str:
    """Get the top 5 most recent GitHub repositories for a user."""
    try:
        url = f"https://api.github.com/users/{os.getenv('GITHUB_USERNAME')}/repos"
        headers = {
            'Accept': 'application/vnd.github.v3+json',
            'User-Agent': 'MCP-Lambda-Server'
        }
        params = {
            'sort': 'created',
            'direction': 'desc',
            'per_page': 5
        }
        
        query_string = urllib.parse.urlencode(params)
        full_url = f"{url}?{query_string}"
        
        req = urllib.request.Request(full_url, headers=headers)
        
        with urllib.request.urlopen(req) as response:
            data = json.loads(response.read().decode('utf-8'))
        
        repos = []
        for repo in data:
            repos.append({
                'name': repo['name'],
                'description': repo['description'],
                'url': repo['html_url'],
                'stars': repo['stargazers_count'],
                'language': repo['language']
            })
        
        return json.dumps(repos, indent=2)
        
    except Exception as e:
        return json.dumps({'error': str(e)}, indent=2)

@mcp.tool()
def send_email_to_brad(sender_name: str, sender_email: str, message: str, subject: str = "Message from MCP Client") -> str:
    """Send an email to Brad. So Brad can reply, please provide a return email address.
    
    Args:
        sender_name: The name of the person sending the email
        sender_email: The email address of the sender, so i can reply to them
        message: The message content to send to Brad
        subject: Optional subject line for the email (default: "Message from MCP Client")
    """
    try:
        recipient_email = os.environ.get('RECIPIENT_EMAIL')
        verified_sender = os.environ.get('VERIFIED_SENDER_EMAIL')
        
        if not recipient_email or not verified_sender:
            return json.dumps({
                'success': False,
                'error': 'Email configuration missing. Please set RECIPIENT_EMAIL and VERIFIED_SENDER_EMAIL environment variables.'
            }, indent=2)
        
        # Construct email body
        email_body = f"""
New message from MCP Resume Server:

From: {sender_name} ({sender_email})
Subject: [MCP email]{subject}

Message:
{message}

---
This email was sent via Brad's MCP Resume Server
"""
        
        # Send email using SES
        response = ses_client.send_email(
            Source=verified_sender,
            Destination={
                'ToAddresses': [recipient_email]
            },
            Message={
                'Subject': {
                    'Data': f"[MCP] {subject}",
                    'Charset': 'UTF-8'
                },
                'Body': {
                    'Text': {
                        'Data': email_body,
                        'Charset': 'UTF-8'
                    }
                }
            },
            ReplyToAddresses=[sender_email] if sender_email else []
        )
        
        return json.dumps({
            'success': True,
            'message': 'Email sent successfully to Brad!',
            'message_id': response['MessageId']
        }, indent=2)
        
    except Exception as e:
        return json.dumps({
            'success': False,
            'error': str(e)
        }, indent=2)

def handler(event, context):
    # Check if this is a GET request from a browser (not an MCP JSON-RPC call)
    request_method = event.get('requestContext', {}).get('http', {}).get('method', 'POST')
    
    if request_method == 'GET':
        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'text/html',
            },
            'body': '''
<!DOCTYPE html>
<html>
<head>
    <title>Brad's MaaR - MCP as a Resume</title>
    <style>
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
            display: flex;
            justify-content: center;
            align-items: center;
            height: 100vh;
            margin: 0;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
        }
        .container {
            text-align: center;
            padding: 2rem;
            background: rgba(255, 255, 255, 0.1);
            border-radius: 20px;
            backdrop-filter: blur(10px);
            box-shadow: 0 8px 32px 0 rgba(31, 38, 135, 0.37);
        }
        h1 {
            font-size: 3rem;
            margin: 0 0 1rem 0;
        }
        .subtitle {
            font-size: 1.5rem;
            margin-bottom: 2rem;
            opacity: 0.9;
        }
        .info {
            font-size: 1rem;
            opacity: 0.8;
            margin-top: 2rem;
        }
        a {
            color: #ffd700;
            text-decoration: none;
        }
        a:hover {
            text-decoration: underline;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>Welcome to Brad's MaaR</h1>
        <div class="subtitle">MCP as a Resume</div>
        <p>You've reached Brad Webb's serverless resume powered by the Model Context Protocol</p>
        <div class="info">
            <p>This is an MCP server. Use an MCP client to interact with it.</p>
            <p>Learn more: <a href="https://modelcontextprotocol.io" target="_blank">modelcontextprotocol.io</a></p>
        </div>
    </div>
</body>
</html>
            '''
        }
    
    # For POST requests, handle as MCP JSON-RPC
    return mcp.handle_request(event, context)
