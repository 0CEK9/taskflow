param(
    [string]$ProjectRef = 'vdjptevyhfriupqxfese'
)

$ErrorActionPreference = 'Stop'

function ConvertTo-TemporaryPlainText([securestring]$SecureValue) {
    $pointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($SecureValue)
    try {
        [Runtime.InteropServices.Marshal]::PtrToStringBSTR($pointer)
    }
    finally {
        [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($pointer)
    }
}

$passwordA = $null
$passwordB = $null
$publishableKey = $null
$secureA = $null
$secureB = $null
$verificationExitCode = 1

try {
    $cliOutput = & npx --yes supabase projects api-keys "--remote=$ProjectRef" --output-format json --agent=no 2>$null
    if ($LASTEXITCODE -ne 0) {
        throw 'Could not read the publishable key from the authenticated Supabase CLI session. Confirm the CLI login and API keys read permission.'
    }

    $apiKeyResponse = ($cliOutput -join "`n") | ConvertFrom-Json
    $publishableKeys = @($apiKeyResponse.keys | Where-Object { $_.type -eq 'publishable' })
    if ($publishableKeys.Count -ne 1 -or [string]::IsNullOrWhiteSpace($publishableKeys[0].api_key)) {
        throw 'The project did not return exactly one publishable key. No keys were displayed.'
    }
    $publishableKey = [string]$publishableKeys[0].api_key

    Write-Host 'Enter the email for each confirmed disposable test account. Password input is hidden.'
    $emailA = (Read-Host 'Test user A email').Trim()
    $secureA = Read-Host 'Test user A password' -AsSecureString
    $emailB = (Read-Host 'Test user B email').Trim()
    $secureB = Read-Host 'Test user B password' -AsSecureString

    if ([string]::IsNullOrWhiteSpace($emailA) -or [string]::IsNullOrWhiteSpace($emailB)) {
        throw 'Both test account email addresses are required.'
    }
    if ($emailA -eq $emailB) {
        throw 'Use two different Supabase test accounts.'
    }

    $passwordA = ConvertTo-TemporaryPlainText $secureA
    $passwordB = ConvertTo-TemporaryPlainText $secureB
    $env:SUPABASE_URL = 'https://vdjptevyhfriupqxfese.supabase.co'
    $env:SUPABASE_PUBLISHABLE_KEY = $publishableKey
    $env:SUPABASE_TEST_USER_A_EMAIL = $emailA
    $env:SUPABASE_TEST_USER_A_PASSWORD = $passwordA
    $env:SUPABASE_TEST_USER_B_EMAIL = $emailB
    $env:SUPABASE_TEST_USER_B_PASSWORD = $passwordB

    & python (Join-Path $PSScriptRoot '..\examples\supabase-demo\verify_rls.py')
    $verificationExitCode = $LASTEXITCODE
}
finally {
    Remove-Item Env:SUPABASE_URL, Env:SUPABASE_PUBLISHABLE_KEY, Env:SUPABASE_TEST_USER_A_EMAIL, Env:SUPABASE_TEST_USER_A_PASSWORD, Env:SUPABASE_TEST_USER_B_EMAIL, Env:SUPABASE_TEST_USER_B_PASSWORD -ErrorAction SilentlyContinue
    $passwordA = $null
    $passwordB = $null
    $publishableKey = $null
    $secureA = $null
    $secureB = $null
    $apiKeyResponse = $null
    $cliOutput = $null
}

exit $verificationExitCode
