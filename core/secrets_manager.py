import os
import urllib.request
import json
import time

def get_secret(secret_name, region_name='us_east-1', max_retries=3, retry_delay=1):
    """
    Retrieves a secret from AWS Secrets Manager via a Lambda extension cache.

    This function leverages the AWS Parameters and Secrets Lambda Extension to
    retrieve secrets from AWS Secrets Manager. By accessing the secrets via
    the parameter store cache, it speeds up the runtime and reduces costs by
    minimizing the number of API calls to Secrets Manager.

    Parameters:
    secret_name (str): The name of the secret to retrieve from Secrets Manager.
    region_name (str): The AWS region where the Secrets Manager secret resides. Defaults to 'us_east-1'.
    max_retries (int): Maximum number of retry attempts if the extension is not ready. Defaults to 3.
    retry_delay (int): Delay in seconds between retry attempts. Defaults to 1.

    Returns:
    dict: The secret data retrieved from Secrets Manager, parsed as a dictionary.
    
    Docs
    https://docs.aws.amazon.com/secretsmanager/latest/userguide/retrieving-secrets_lambda.html
    """

    # Retrieve the port number for the local HTTP server from environment variables
    secrets_extension_http_port = os.getenv('PARAMETERS_SECRETS_EXTENSION_HTTP_PORT', '2773')
    
    # Construct the endpoint URL to retrieve the secret from the local HTTP server
    secrets_extension_endpoint = f"http://localhost:{secrets_extension_http_port}/secretsmanager/get?secretId={secret_name}"

    # Create the headers needed to make the request, including the AWS session token
    headers = {
        "X-Aws-Parameters-Secrets-Token": os.environ.get('AWS_SESSION_TOKEN')
    }

    last_error = None
    for attempt in range(max_retries):
        try:
            # Make the HTTP GET request to the local endpoint to retrieve the secret
            req = urllib.request.Request(secrets_extension_endpoint, headers=headers)
            with urllib.request.urlopen(req) as response:
                # Read the response and decode it to get the secret data
                secret_data = response.read()
                secret = json.loads(secret_data.decode('utf-8'))["SecretString"]
            
            # Parse the secret JSON string into a Python dictionary
            data = json.loads(secret)
            
            # Return the parsed secret data
            return data
        except Exception as e:
            last_error = e
            if attempt < max_retries - 1:
                time.sleep(retry_delay)
                continue
            else:
                raise Exception(f"Failed to retrieve secret after {max_retries} attempts. Last error: {str(last_error)}")