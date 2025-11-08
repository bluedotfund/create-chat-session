# Create Chat Session Endpoint

## Overview
This is a Lambda function that handles creating a chat session for OpenAI API agent. This tutorial will guide you through setting up the complete infrastructure needed to deploy this function as a REST API endpoint.

## Prerequisites
- AWS Account with access to Lambda, Secrets Manager, IAM, and API Gateway
- OpenAI Account with API access
- Basic understanding of AWS services
- (Optional) Next.js application to integrate with the endpoint

---

## Tutorial Steps

### Step 1: Create OpenAI Workflow

1. Go to the **OpenAI Agent Builder**
2. Create a new workflow with your desired configuration
3. **Publish** the workflow
4. Copy the **Workflow ID** that is generated
5. Save this ID - you'll need it in Step 3

### Step 2: Set Up OpenAI API Key in AWS Secrets Manager

1. Generate an **OpenAI API Key** from your OpenAI account
2. Go to **AWS Secrets Manager** in your AWS Console
3. Click **Store a new secret**
4. Select **Other type of secret**
5. Add a key-value pair:
   - Key: `api_key`
   - Value: Your OpenAI API key
6. Name your secret (e.g., `openai-api-key`)
7. Click through and **Create secret**
8. **Copy the Secret ARN** - you'll need this for Step 4

### Step 3: Configure Lambda Function

1. Open `lambda_function.py` in this repository
2. Update the following values with your information:
   - `DEFAULT_WORKFLOW_ID`: Paste the Workflow ID from Step 1
   - `SECRET_NAME`: Enter the name of your secret from Step 2
   - `SECRET_FIELD`: Should be `api_key` (or whatever you named the field)
3. Create a ZIP file with all the files in this repository:
   - Include `lambda_function.py`
   - Include the `core/` directory with `secrets_manager.py`
   - Maintain the folder structure
4. Go to **AWS Lambda** in your AWS Console
5. Click **Create function**
6. Choose **Author from scratch**
7. Configure:
   - Function name: `create-chat-session`
   - Runtime: **Python 3.12**
8. Click **Create function**
9. Upload your code:
   - In the **Code** tab, click **Upload from** → **.zip file**
   - Click **Upload** and select the ZIP file you created
   - Click **Save**

### Step 4: Create IAM Policy for Secrets Access

1. Go to **IAM** in your AWS Console
2. Navigate to **Policies** and click **Create Policy**
3. Select the **JSON** tab
4. Paste the following policy, replacing `YOUR-SECRET-ARN` with the ARN from Step 2:

```json
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Sid": "VisualEditor0",
            "Effect": "Allow",
            "Action": "secretsmanager:GetSecretValue",
            "Resource": "YOUR-SECRET-ARN"
        }
    ]
}
```

5. Click **Next**, name your policy (e.g., `OpenAI-Secrets-Access`)
6. Click **Create policy**

### Step 5: Verify Lambda Deployment

1. After uploading the ZIP file in Step 3, verify your code was uploaded correctly
2. In the **Code** tab, you should see:
   - `lambda_function.py` in the root
   - `core/secrets_manager.py` in the core directory
3. The function is automatically saved when you upload the ZIP file

### Step 6: Attach IAM Policy to Lambda Role

1. In your Lambda function, go to **Configuration** tab
2. Click **Permissions** in the left sidebar
3. Under **Execution role**, click the **Role name** link
4. Click **Add permissions** → **Attach policies**
5. Search for the policy you created in Step 4
6. Select it and click **Add permissions**

Your Lambda function can now securely access your OpenAI API key!

### Step 7: Add Secrets Manager Lambda Layer

1. In your Lambda function, go to the **Code** tab
2. Scroll down to the **Layers** section at the bottom
3. Click **Add a layer**
4. Select **AWS layers**
5. Choose **AWS-Parameters-and-Secrets-Lambda-Extension**
6. Select **version 21** (or latest available)
7. Click **Add**

### Step 8: Create API Gateway REST API

1. Go to **API Gateway** in your AWS Console
2. Click **Create API**
3. Choose **REST API** (not private) and click **Build**
4. Configure:
   - Protocol: REST
   - Create new API: New API
   - API name: `chat-session-api`
5. Click **Create API**

### Step 9: Create API Resource

1. In your newly created API, select the **/** root
2. Click **Create Resource**
3. Configure:
   - Resource path: `/`
   - Resource name: `create-chat-session`
   - **Enable CORS**: Check this box
4. Click **Create Resource**

### Step 10: Create POST Method

1. Select the `/create-chat-session` resource you just created
2. Click **Create Method**
3. Configure:
   - Method type: **POST**
   - Integration type: **Lambda Function**
   - **Enable Lambda proxy integration**: Check this box
   - Lambda function: Select your function from Step 5
   - Region: Your Lambda's region
4. Click **Create Method**

### Step 11: Deploy API

1. Click the **Deploy API** button
2. Deployment stage:
   - If no stages exist: Select **New Stage** and name it `v1`
   - If stages exist: Select your desired stage
3. Click **Deploy**

### Step 12: Get Your API Endpoint URL

1. After deployment, go to **Stages** in the left sidebar
2. Expand your stage (e.g., `v1`)
3. Click on `/create-chat-session`
4. Click on **POST**
5. You'll see the **Invoke URL** at the top
6. **Copy this URL** - this is your API endpoint!

### Step 13: (Optional) Integrate with Next.js Application

If you have a Next.js application:

1. Open `app/api/create-session/route.ts` in your Next.js project
2. Find the `LAMBDA_ENDPOINT` variable
3. Paste the Invoke URL from Step 12
4. Save the file

---

## Testing Your Endpoint

You can test your endpoint using curl:

```bash
curl -X POST https://your-api-gateway-url/v1/create-chat-session \
  -H "Content-Type: application/json" \
  -d '{"workflow_id": "your-workflow-id"}'
```

---

## Troubleshooting

- **403 Forbidden**: Check IAM permissions are correctly attached (Step 6)
- **500 Internal Error**: Check CloudWatch Logs in Lambda for detailed error messages
- **CORS Issues**: Ensure CORS is enabled on your API Gateway resource (Step 9)
- **Secret Access Error**: Verify the Secrets Manager layer is added (Step 7)

---

## Summary

You've successfully:
- ✅ Created an OpenAI workflow
- ✅ Secured your API key in AWS Secrets Manager
- ✅ Deployed a Lambda function
- ✅ Configured IAM permissions
- ✅ Set up API Gateway as a REST endpoint
- ✅ Integrated with your application

Your chat session endpoint is now live and ready to use!