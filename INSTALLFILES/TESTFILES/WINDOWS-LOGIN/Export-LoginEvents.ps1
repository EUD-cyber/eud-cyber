param(
    [Parameter(Mandatory=$true)][string]$UserName,
    [datetime]$Since = (Get-Date).AddMinutes(-15),
    [string]$CsvPath = '.\login-events.csv'
)
$ErrorActionPreference = 'Stop'
if (Test-Path -LiteralPath $CsvPath) { throw 'Output already exists; choose a fresh evidence filename.' }
$rows = @(Get-WinEvent -FilterHashtable @{LogName='Security'; Id=4624,4625; StartTime=$Since} | ForEach-Object {
    $record = $_
    $xml = [xml]$record.ToXml()
    $fields = @{}
    foreach ($field in $xml.Event.EventData.Data) { $fields[[string]$field.Name] = [string]$field.'#text' }
    if ($fields['TargetUserName'] -eq $UserName) {
        [pscustomobject]@{
            TimeUtc = $record.TimeCreated.ToUniversalTime().ToString('o')
            EventId = $record.Id
            RecordId = $record.RecordId
            UserName = $fields['TargetUserName']
            Domain = $fields['TargetDomainName']
            LogonType = $fields['LogonType']
            SourceIp = $fields['IpAddress']
            Status = $fields['Status']
            SubStatus = $fields['SubStatus']
        }
    }
})
if ($rows.Count -eq 0) { throw 'No matching user events; check account, time window and auditing.' }
$rows | Sort-Object TimeUtc | Export-Csv -LiteralPath $CsvPath -NoTypeInformation -Encoding UTF8
$rows | Sort-Object TimeUtc | Format-Table -AutoSize
