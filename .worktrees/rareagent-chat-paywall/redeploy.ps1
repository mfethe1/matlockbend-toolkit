$mutation = '{"query":"mutation { serviceInstanceRedeploy(environmentId: \"e27cb169-328e-4e91-96d6-a840c20f4a31\", serviceId: \"932e463a-c8a9-4134-91e3-846a2e46f97d\") }"}'

$configPath = "$env:USERPROFILE\.railway\config.json"
$config = Get-Content $configPath | ConvertFrom-Json
$token = $config.user.token

$headers = @{
    "Content-Type" = "application/json"
    "Authorization" = "Bearer $token"
}

try {
    $response = Invoke-RestMethod -Uri "https://backboard.railway.app/graphql/v2" -Method Post -Headers $headers -Body $mutation
    Write-Host "Response:" ($response | ConvertTo-Json -Depth 5)
} catch {
    Write-Host "Error: $($_.Exception.Message)"
    Write-Host "Details: $($_.ErrorDetails.Message)"
}
