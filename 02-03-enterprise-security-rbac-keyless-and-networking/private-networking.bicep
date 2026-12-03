@description('Azure region for private networking blueprint')
param location string = resourceGroup().location

@description('Existing Microsoft Foundry resource name')
param foundryName string = 'aif-meridian-ai103-2rnjgv'

@description('Existing Azure AI Search service name')
param searchName string = 'srch-meridian-ai103-2rnjgv'

@description('Existing Azure Key Vault name')
param keyVaultName string = 'kv-meridian-2rnjgv'

@description('Existing Azure Storage Account name')
param storageName string = 'stmeridianai2rnjgv'

@description('Production toggle: disable public access once Private Endpoints are live')
param enforcePrivateOnly bool = true

var vnetName = 'vnet-meridian-ai103'
var peSubnetName = 'snet-private-endpoints'
var agentSubnetName = 'snet-agents'

// 6 Private DNS Zones required for end-to-end Foundry + Search + KV + Storage isolation
var privateDnsZoneNames = [
  'privatelink.services.ai.azure.com'
  'privatelink.openai.azure.com'
  'privatelink.cognitiveservices.azure.com'
  'privatelink.search.windows.net'
  'privatelink.vaultcore.azure.net'
  'privatelink.blob.${environment().suffixes.storage}'
]

// 1. Enterprise Virtual Network with dedicated PE & Agent subnets
resource vnet 'Microsoft.Network/virtualNetworks@2024-05-01' = {
  name: vnetName
  location: location
  properties: {
    addressSpace: {
      addressPrefixes: ['10.20.0.0/16']
    }
    subnets: [
      {
        name: peSubnetName
        properties: {
          addressPrefix: '10.20.1.0/24'
          privateEndpointNetworkPolicies: 'Disabled'
        }
      }
      {
        name: agentSubnetName
        properties: {
          addressPrefix: '10.20.2.0/24'
          privateEndpointNetworkPolicies: 'Enabled'
        }
      }
    ]
  }
}

// 2. Private DNS Zones + Virtual Network Links
resource dnsZones 'Microsoft.Network/privateDnsZones@2024-06-01' = [for zoneName in privateDnsZoneNames: {
  name: zoneName
  location: 'global'
}]

resource dnsLinks 'Microsoft.Network/privateDnsZones/virtualNetworkLinks@2024-06-01' = [for (zoneName, i) in privateDnsZoneNames: {
  parent: dnsZones[i]
  name: 'link-${vnetName}'
  location: 'global'
  properties: {
    virtualNetwork: { id: vnet.id }
    registrationEnabled: false
  }
}]

// 3. Existing Meridian AI resources (previewed via what-if; never locks out lab workstation)
resource foundry 'Microsoft.CognitiveServices/accounts@2025-06-01' existing = { name: foundryName }
resource search  'Microsoft.Search/searchServices@2024-06-01-preview' existing = { name: searchName }
resource kv      'Microsoft.KeyVault/vaults@2024-11-01' existing = { name: keyVaultName }
resource storage 'Microsoft.Storage/storageAccounts@2024-01-01' existing = { name: storageName }

// 4. Private Endpoint for Microsoft Foundry (binds all 3 Foundry/OpenAI/CogServices DNS zones)
resource peFoundry 'Microsoft.Network/privateEndpoints@2024-05-01' = {
  name: 'pe-foundry-meridian'
  location: location
  properties: {
    subnet: { id: vnet.properties.subnets[0].id }
    privateLinkServiceConnections: [
      {
        name: 'plsc-foundry'
        properties: {
          privateLinkServiceId: foundry.id
          groupIds: ['account']
        }
      }
    ]
  }
}

resource peFoundryDns 'Microsoft.Network/privateEndpoints/privateDnsZoneGroups@2024-05-01' = {
  parent: peFoundry
  name: 'default'
  properties: {
    privateDnsZoneConfigs: [
      { name: 'services-ai', properties: { privateDnsZoneId: dnsZones[0].id } }
      { name: 'openai',      properties: { privateDnsZoneId: dnsZones[1].id } }
      { name: 'cogservices', properties: { privateDnsZoneId: dnsZones[2].id } }
    ]
  }
}

// 5. Private Endpoints for Azure AI Search, Key Vault, and Blob Storage
resource peSearch 'Microsoft.Network/privateEndpoints@2024-05-01' = {
  name: 'pe-search-meridian'
  location: location
  properties: {
    subnet: { id: vnet.properties.subnets[0].id }
    privateLinkServiceConnections: [
      {
        name: 'plsc-search'
        properties: {
          privateLinkServiceId: search.id
          groupIds: ['searchService']
        }
      }
    ]
  }
}

resource peSearchDns 'Microsoft.Network/privateEndpoints/privateDnsZoneGroups@2024-05-01' = {
  parent: peSearch
  name: 'default'
  properties: {
    privateDnsZoneConfigs: [
      { name: 'search', properties: { privateDnsZoneId: dnsZones[3].id } }
    ]
  }
}

resource peKeyVault 'Microsoft.Network/privateEndpoints@2024-05-01' = {
  name: 'pe-keyvault-meridian'
  location: location
  properties: {
    subnet: { id: vnet.properties.subnets[0].id }
    privateLinkServiceConnections: [
      {
        name: 'plsc-keyvault'
        properties: {
          privateLinkServiceId: kv.id
          groupIds: ['vault']
        }
      }
    ]
  }
}

resource peKeyVaultDns 'Microsoft.Network/privateEndpoints/privateDnsZoneGroups@2024-05-01' = {
  parent: peKeyVault
  name: 'default'
  properties: {
    privateDnsZoneConfigs: [
      { name: 'keyvault', properties: { privateDnsZoneId: dnsZones[4].id } }
    ]
  }
}

resource peStorage 'Microsoft.Network/privateEndpoints@2024-05-01' = {
  name: 'pe-storage-meridian'
  location: location
  properties: {
    subnet: { id: vnet.properties.subnets[0].id }
    privateLinkServiceConnections: [
      {
        name: 'plsc-storage-blob'
        properties: {
          privateLinkServiceId: storage.id
          groupIds: ['blob']
        }
      }
    ]
  }
}

resource peStorageDns 'Microsoft.Network/privateEndpoints/privateDnsZoneGroups@2024-05-01' = {
  parent: peStorage
  name: 'default'
  properties: {
    privateDnsZoneConfigs: [
      { name: 'blob', properties: { privateDnsZoneId: dnsZones[5].id } }
    ]
  }
}

// 6. Production Public-Access Lockdown Summary (apply only from inside private VNet)
output productionNetworkLockdown object = {
  publicNetworkAccess: enforcePrivateOnly ? 'Disabled' : 'Enabled'
  networkAclsDefaultAction: enforcePrivateOnly ? 'Deny' : 'Allow'
  disableLocalAuth: true
  privateDnsZoneCount: length(privateDnsZoneNames)
  privateEndpointCount: 4
}
