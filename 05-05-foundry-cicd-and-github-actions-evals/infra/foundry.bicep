@description('Target deployment environment (dev or prod)')
@allowed(['dev', 'prod'])
param environment string

@description('Azure region for Microsoft Foundry resources')
param location string = resourceGroup().location

@description('Base naming prefix for Meridian FieldOps')
param prefix string = 'meridian'

@description('TPM capacity (in thousands) for gpt-4.1-mini')
@minValue(5)
@maxValue(200)
param miniModelCapacity int = 10

@description('GitHub organization/repository for OIDC federation')
param githubOrgRepo string = 'meridian-fieldops/meridian-fieldops-ai'

var suffix = take(uniqueString(resourceGroup().id, environment), 6)
var foundryName = 'aif-${prefix}-${environment}-${suffix}'
var projectName = 'meridian-fieldops-${environment}'
var identityName = 'id-${prefix}-cicd-${environment}'

// 1. Microsoft Foundry Resource with local API-key auth disabled
resource foundry 'Microsoft.CognitiveServices/accounts@2025-06-01' = {
  name: foundryName
  location: location
  kind: 'AIServices'
  sku: { name: 'S0' }
  identity: { type: 'SystemAssigned' }
  properties: {
    allowProjectManagement: true
    customSubDomainName: foundryName
    disableLocalAuth: true
    publicNetworkAccess: 'Enabled'
  }
}

// 2. Environment-scoped Foundry Project
resource foundryProject 'Microsoft.CognitiveServices/accounts/projects@2025-06-01' = {
  parent: foundry
  name: projectName
  location: location
  identity: { type: 'SystemAssigned' }
  properties: {
    displayName: 'Meridian FieldOps (${toUpper(environment)})'
    description: 'CI/CD managed Foundry project for ${environment}'
  }
}

// 3. Parameterized Model Deployment (dev cap=10 -> prod cap=40)
resource miniDeployment 'Microsoft.CognitiveServices/accounts/deployments@2025-06-01' = {
  parent: foundry
  name: 'gpt-4.1-mini'
  sku: {
    name: 'GlobalStandard'
    capacity: miniModelCapacity
  }
  properties: {
    model: {
      format: 'OpenAI'
      name: 'gpt-4.1-mini'
      version: '2025-04-14'
    }
  }
}

// 4. Passwordless CI/CD User-Assigned Managed Identity + OIDC Federation
resource cicdIdentity 'Microsoft.ManagedIdentity/userAssignedIdentities@2023-01-31' = {
  name: identityName
  location: location
}

resource oidcCredential 'Microsoft.ManagedIdentity/userAssignedIdentities/federatedIdentityCredentials@2023-01-31' = {
  parent: cicdIdentity
  name: environment == 'prod' ? 'github-main-prod' : 'github-pr-eval'
  properties: {
    issuer: 'https://token.actions.githubusercontent.com'
    subject: environment == 'prod'
      ? 'repo:${githubOrgRepo}:environment:production'
      : 'repo:${githubOrgRepo}:pull_request'
    audiences: ['api://AzureADTokenExchange']
  }
}

// Safe outputs only: zero API keys or client secrets
output foundryResourceName string = foundry.name
output foundryProjectEndpoint string = 'https://${foundryName}.services.ai.azure.com/api/projects/${projectName}'
output deploymentCapacity int = miniDeployment.sku.capacity
output cicdIdentityName string = cicdIdentity.name
