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

# CloudFront secret for validating requests
CLOUDFRONT_SECRET = os.environ.get('CLOUDFRONT_SECRET', '')

# Initialize DynamoDB
dynamodb = boto3.resource('dynamodb')
table_name = os.environ.get('TABLE_NAME')
table = dynamodb.Table(table_name)

@mcp.tool()
def get_contact_info() -> str:
    """Get stored contact information for Brad, such as email, linkedin, github, etc."""
    try:
        response = table.get_item(
            Key={'category': 'contact_info'}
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
def get_brads_articles() -> str:
    """Search for Brad's Medium articles using Medium API."""
    try:
        medium_username = os.getenv('MEDIUM_USERNAME')
        rss_url = f"https://medium.com/@{medium_username}/latest"
        
        # Use Medium's RSS feed to get articles
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        
        response = requests.get(rss_url, headers=headers)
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
def get_brads_skillset() -> str:
    """Get Brad's skillset from DynamoDB."""
    try:
        response = table.get_item(
            Key={'category': 'brads_skillset'}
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

def handler(event, context):
    return mcp.handle_request(event, context)
