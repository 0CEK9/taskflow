param(
    [string]$ProjectRef = 'vdjptevyhfriupqxfese'
)

$ErrorActionPreference = 'Continue'
$cliOutput = $null
$keyResponse = $null
$publishableKey = $null
$serviceRoleKey = $null
$verificationExitCode = 1

try {
    $cliOutput = & npx --yes supabase projects api-keys "--remote=$ProjectRef" --output-format json --agent=no 2>$null
    if ($LASTEXITCODE -ne 0) {
        throw 'Supabase CLI could not read keys for the authenticated project.'
    }
    $keyResponse = ($cliOutput -join "`n") | ConvertFrom-Json
    $publishable = @($keyResponse.keys | Where-Object { $_.type -eq 'publishable' -and $_.api_key })
    $service = @($keyResponse.keys | Where-Object { $_.type -eq 'legacy' -and $_.name -eq 'service_role' -and $_.api_key })
    if ($publishable.Count -ne 1 -or $service.Count -ne 1) {
        throw 'The authenticated CLI did not return the required project key types.'
    }

    $publishableKey = [string]$publishable[0].api_key
    $serviceRoleKey = [string]$service[0].api_key
    $env:SUPABASE_URL = "https://$ProjectRef.supabase.co"
    $env:SUPABASE_PUBLISHABLE_KEY = $publishableKey
    $env:SUPABASE_SERVICE_ROLE_KEY = $serviceRoleKey

    & python (Join-Path $PSScriptRoot 'run-disposable-live-rls.py')
    $verificationExitCode = $LASTEXITCODE
}
catch {
    Write-Error $_.Exception.Message
    $verificationExitCode = 1
}
finally {
    Remove-Item Env:SUPABASE_URL, Env:SUPABASE_PUBLISHABLE_KEY, Env:SUPABASE_SERVICE_ROLE_KEY -ErrorAction SilentlyContinue
    $publishableKey = $null
    $serviceRoleKey = $null
    $keyResponse = $null
    $cliOutput = $null
}

exit $verificationExitCode
