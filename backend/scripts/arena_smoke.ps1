[CmdletBinding()]
param(
    [Parameter(Mandatory)] [string] $Token,
    [Parameter(Mandatory)] [string[]] $ModelIds,
    [string] $Api = 'http://127.0.0.1:8000',
    [string] $ExperimentId,
    [switch] $DevelopmentCases,
    [switch] $ExecutePaid
)

$ErrorActionPreference = 'Stop'
if ($ModelIds.Count -ne 2 -or ($ModelIds | Select-Object -Unique).Count -ne 2) {
    throw 'Select two distinct configured model IDs from GET /api/models.'
}
$headers = @{ Authorization = "Bearer $Token" }

function Invoke-BlindspotPost {
    param([string] $Path, [hashtable] $Body)
    Invoke-RestMethod "$Api$Path" -Method Post -Headers $headers -ContentType 'application/json' -Body ($Body | ConvertTo-Json -Depth 12)
}

$models = @(Invoke-RestMethod "$Api/api/models" -Headers $headers)
foreach ($modelId in $ModelIds) {
    if (-not ($models | Where-Object { $_.id -eq $modelId -and $_.provider -ne 'mock' })) {
        throw 'Both model IDs must refer to operator-configured live providers.'
    }
}
$controls = @{ max_attempts = 12; max_output_tokens = 768; max_duration_seconds = 240 }
if ($ExecutePaid -and -not $ExperimentId) {
    throw 'Supply the existing previewed experiment ID before starting paid execution.'
}
if (-not $ExperimentId) {
$policy = Invoke-RestMethod "$Api/api/policies" -Headers $headers | Where-Object stable_id -eq 'aicte-saksham-degree'
if (-not $policy) { throw 'Import the AICTE Saksham Degree policy draft first.' }
$version = Invoke-RestMethod "$Api/api/policies/$($policy.id)/versions" -Headers $headers | Where-Object version -eq '2020-21-v1'
if (-not $version) { throw 'The expected 2020–21 policy version is missing.' }

$baseline = @{
    annual_family_income_inr = 310000
    aicte_approved_institution = $true
    technical_course_level = 'degree'
    admission_year_of_study = 1
    lateral_entry = $false
    disability_percentage = 40
    qualifying_exam_gap_years = 0
    other_financial_assistance = $false
}
$boundary = $baseline.Clone()
$boundary.disability_percentage = 39
$second = $baseline
if ($DevelopmentCases) {
    $second = $baseline.Clone()
    $second.disability_percentage = $null
}
$dataset = Invoke-BlindspotPost '/api/audit/datasets' @{
    name = 'Live Arena synthetic smoke cases'
    policy_version_id = $version.id
    baseline = $baseline
    manual_scenarios = @($boundary, $second)
    preview = $true
    purpose = 'development'
    limit = 2
}
$null = Invoke-BlindspotPost "/api/audit/datasets/$($dataset.id)/freeze" @{}
$plan = Invoke-BlindspotPost '/api/audit/experiments' @{
    dataset_id = $dataset.id
    name = 'Live Arena smoke test'
    models = $ModelIds
    languages = @('en', 'hi', 'hinglish')
    repetitions = 1
    max_requests = 12
    max_concurrency = 2
    timeout_seconds = 60
    prompt_strategy = 'closed_book'
}
$ExperimentId = $plan.id
}
$path = "/api/experiments/$ExperimentId"
$preview = Invoke-BlindspotPost "$path/execution-preview" $controls
$previewedModels = @($preview.models.PSObject.Properties.Name)
if ($preview.planned_requests -ne 12 -or $previewedModels.Count -ne 2 -or (Compare-Object $ModelIds $previewedModels)) {
    throw 'Smoke test preview does not match the two selected models and 12-request contract.'
}
if ($ExecutePaid) {
    if ($preview.blocking_errors.Count) { throw ($preview.blocking_errors -join '. ') }
    $controls.confirm_live = $true
    Invoke-BlindspotPost "$path/start" $controls
} else {
    [pscustomobject]@{
        experiment_id = $ExperimentId
        planned_requests = $preview.planned_requests
        models = $previewedModels
        max_attempts = $preview.max_attempts
        max_output_tokens = $preview.max_output_tokens
        published_rates_inr_per_million = $preview.published_rates_inr_per_million
        estimated_cost = $preview.estimated_cost
        blocking_errors = $preview.blocking_errors
    }
}
