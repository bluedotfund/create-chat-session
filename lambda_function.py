"""
AWS Lambda Function for OpenAI Chatkit Session Creation

This Lambda function serves as a backend API endpoint that creates OpenAI Chatkit sessions.
It handles incoming API requests, retrieves credentials from AWS Secrets Manager, and
communicates with the OpenAI Chatkit API to establish new chat sessions.

Key Features:
- Secure API key management via AWS Secrets Manager
- Flexible workflow ID resolution with multiple fallback options
- User ID management (provided or auto-generated)
- File upload configuration support
- CORS-enabled for web application integration
- Comprehensive error handling and logging

Environment Requirements:
- AWS Secrets Manager secret containing OpenAI API key
- IAM permissions to access the specified secret
- Internet connectivity to reach OpenAI API endpoints
"""

# Configuration Constants (EDIT THESE VALUES)
SECRET_NAME = 'YOUR-OPENAI-SECRET-KEY-NAME'  # Name of the AWS Secrets Manager secret containing OpenAI API key
SECRET_FIELD = 'api_key'  # JSON field name within the secret that contains the API key value
DEFAULT_WORKFLOW_ID = 'YOUR-OPENAI-WORKFLOW-ID'  # Fallback OpenAI workflow ID when not specified in request

try:
    import urllib.request
    import urllib.parse
    import urllib.error
    import uuid
    import json
    import os
    from core.secrets_manager import get_secret
except Exception as e:
    print('Error importing libraries: {}'.format(e))

# CORS (Cross-Origin Resource Sharing) headers for API responses
# These headers enable web applications from any origin to call this Lambda function
# through API Gateway, which is essential for browser-based clients
CORS_HEADERS = {
    'Access-Control-Allow-Origin': '*',  # Allow requests from any origin (consider restricting in production)
    'Access-Control-Allow-Headers': 'Content-Type,X-Amz-Date,Authorization,X-Api-Key,X-Amz-Security-Token',
    'Access-Control-Allow-Methods': 'OPTIONS,POST,GET'  # Allowed HTTP methods
}

def lambda_handler(event, context):
    """
    AWS Lambda handler function for creating OpenAI Chatkit sessions.
    
    This function processes incoming API Gateway requests to create new Chatkit sessions.
    It extracts configuration from the request body, retrieves the OpenAI API key from
    AWS Secrets Manager, and makes an authenticated request to the OpenAI Chatkit API.
    
    Request Body Structure (all fields optional):
        {
            "workflow": {"id": "workflow_123"},  # Workflow configuration object
            "workflowId": "workflow_123",        # Alternative workflow ID field
            "user": "user_456",                   # User identifier
            "userId": "user_456",                 # Alternative user ID field
            "chatkit_configuration": {
                "file_upload": {
                    "enabled": true               # Enable/disable file uploads
                }
            }
        }
    
    Args:
        event (dict): AWS Lambda event object containing:
            - body (str): JSON string with request parameters
            - headers (dict): HTTP headers from the request
        context (object): AWS Lambda context object with runtime information
    
    Returns:
        dict: API Gateway response object with the following structure:
            {
                'statusCode': int,              # HTTP status code (200, 400, 500)
                'headers': dict,                # CORS headers
                'body': str                     # JSON string with response data
            }
    
    Response Body (Success - 200):
        {
            "client_secret": "cs_..."  # Chatkit client secret for session authentication
        }
    
    Response Body (Error - 400/500):
        {
            "error": "Error message",
            "details": "Detailed error information"
        }
    
    Raises:
        No exceptions are raised; all errors are caught and returned as HTTP responses.
    
    Example:
        >>> event = {
        ...     'body': '{"workflowId": "wf_123", "userId": "user_456"}',
        ...     'headers': {'Content-Type': 'application/json'}
        ... }
        >>> response = lambda_handler(event, context)
        >>> response['statusCode']
        200
    """
    print(event)
    
    # ============================================================================
    # STEP 1: Extract and Parse Request Data
    # ============================================================================
    # Get the raw body and headers from the API Gateway event
    raw_body = event.get('body', '{}')
    request_headers = event.get('headers', {})
    
    # Parse the JSON request body, handling malformed JSON gracefully
    try:
        parsed_body = json.loads(raw_body) if raw_body else {}
    except json.JSONDecodeError as e:
        print(f"Invalid JSON in request body: {e}")
        return {
            'statusCode': 400,
            'headers': CORS_HEADERS,
            'body': json.dumps({'error': 'Invalid JSON in request body'})
        }
    
    # ============================================================================
    # STEP 2: Resolve Workflow ID
    # ============================================================================
    # Resolve workflow ID from request body with multiple fallback options
    # Priority order:
    #   1. parsed_body.workflow.id (nested object format)
    #   2. parsed_body.workflowId (flat format)
    #   3. DEFAULT_WORKFLOW_ID (fallback constant)
    resolved_workflow_id = None
    if parsed_body:
        # Try to extract from nested workflow.id structure
        if isinstance(parsed_body.get('workflow'), dict):
            resolved_workflow_id = parsed_body['workflow'].get('id')
        # Try to extract from flat workflowId field
        if not resolved_workflow_id:
            resolved_workflow_id = parsed_body.get('workflowId')
    
    # Use default workflow ID if none was provided in the request
    if not resolved_workflow_id:
        resolved_workflow_id = DEFAULT_WORKFLOW_ID
    
    print(f"Using workflow ID: {resolved_workflow_id}")
    
    # ============================================================================
    # STEP 3: Extract File Upload Configuration
    # ============================================================================
    # Check if file upload functionality should be enabled for this session
    # Reads from parsed_body.chatkit_configuration.file_upload.enabled
    file_upload_enabled = False
    if parsed_body and isinstance(parsed_body.get('chatkit_configuration'), dict):
        chatkit_config = parsed_body['chatkit_configuration']
        if isinstance(chatkit_config.get('file_upload'), dict):
            file_upload_enabled = chatkit_config['file_upload'].get('enabled', False)
    
    print(f"File upload enabled: {file_upload_enabled}")
    
    # ============================================================================
    # STEP 4: Resolve User ID
    # ============================================================================
    # Determine the user identifier for this session
    # Priority order:
    #   1. parsed_body.user
    #   2. parsed_body.userId
    #   3. Auto-generated UUID (if no user ID provided)
    user_id = None
    if parsed_body:
        user_id = parsed_body.get('user') or parsed_body.get('userId')
    
    # Generate a new UUID-based user ID if none was provided in the request
    if not user_id:
        user_id = str(uuid.uuid4())
        print(f"Generated new user ID: {user_id}")
    else:
        print(f"Using provided user ID: {user_id}")

    # ============================================================================
    # STEP 5: Retrieve OpenAI API Key from AWS Secrets Manager
    # ============================================================================
    print("Get API key from AWS Secrets Manager...")
    try:
        # Securely retrieve the OpenAI API key from AWS Secrets Manager
        # The secret is expected to be a JSON object with a field named by SECRET_FIELD
        api_key = get_secret(SECRET_NAME)[SECRET_FIELD]
    except Exception as e:
        print(f"Failed to retrieve API key: {e}")
        return {
            'statusCode': 400,
            'headers': CORS_HEADERS,
            'body': json.dumps({'error': 'API key not found'})
        }
    
    # ============================================================================
    # STEP 6: Create Chatkit Session via OpenAI API
    # ============================================================================
    try:
        # OpenAI Chatkit API endpoint for creating new sessions
        url = "https://api.openai.com/v1/chatkit/sessions"
        
        # Set up HTTP headers for the OpenAI API request
        # Note: OpenAI-Beta header is required to access the Chatkit beta API
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
            "OpenAI-Beta": "chatkit_beta=v1",
        }
        
        # Construct the request body with all resolved configuration values
        data = {
            "workflow": {"id": resolved_workflow_id},
            "user": user_id,
            "chatkit_configuration": {
                "file_upload": {
                    "enabled": file_upload_enabled
                }
            }
        }
        
        # Encode the data dictionary as a JSON byte string
        json_data = json.dumps(data).encode('utf-8')
        
        # Create the HTTP request object with the URL, data, headers, and method
        req = urllib.request.Request(url, data=json_data, headers=headers, method='POST')
        
        # Execute the POST request to the OpenAI API
        try:
            with urllib.request.urlopen(req) as response:
                # Read and parse the response from OpenAI
                response_data = response.read().decode('utf-8')
                session_data = json.loads(response_data)
        except urllib.error.HTTPError as e:
            # Handle HTTP errors from the OpenAI API (4xx, 5xx status codes)
            error_body = e.read().decode('utf-8')
            print(f"Error from OpenAI API: {e.code} - {error_body}")
            return {
                'statusCode': e.code,
                'headers': CORS_HEADERS,
                'body': json.dumps({'error': 'Error creating chat session', 'details': error_body})
            }
        
        # Return successful response with the client_secret for session authentication
        return {
            'statusCode': 200,
            'headers': CORS_HEADERS,
            'body': json.dumps({'client_secret': session_data.get('client_secret')})
        }
        
    except Exception as e:
        # Catch-all exception handler for any unexpected errors during session creation
        # This ensures the Lambda function always returns a proper HTTP response
        print(f"Error creating session: {e}")
        return {
            'statusCode': 500,
            'headers': CORS_HEADERS,
            'body': json.dumps({'error': 'Internal server error', 'details': str(e)})
        }
