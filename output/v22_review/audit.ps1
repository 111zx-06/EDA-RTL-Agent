# Run in PowerShell 7 from C:\workspace\EDA. Recheck archived live tasks and export raw numbers.
$ErrorActionPreference = "Stop"
$rows = foreach ($batch in @("v22_live_full_ad_r1","v22_live_c4_c7","v22_live_c4_c7_model_plans")) {
    $base="output/$batch"
    $res=Get-Content "$base/results.json" -Raw -Encoding utf8 | ConvertFrom-Json
    $man=Get-Content "$base/manifest.json" -Raw -Encoding utf8 | ConvertFrom-Json
    if($res.rows.Count -ne $man.tasks.Count -or $man.mode -ne "live"){throw "missing or non-live"}
    $seen = @{}
    $index=0
    foreach($row in $res.rows) {
        $c=$row.case
        $key="$($row.suite)/$($row.repeat)/$($row.variant)/$c"
        if ($seen.ContainsKey($key)){throw "duplicate $key"}
        $seen[$key]=$true
        $loc="$base/$($row.suite)/$($row.repeat)/$($row.variant)/$c"
        $s=Get-Content "$loc/summary.json" -Raw -Encoding utf8 | ConvertFrom-Json
        $v=$s.final_verdict
        $b=$s.baseline_metrics
        $task=$man.tasks[$index++]
        if($c -ne $s.case_id -or $task.case -ne $c -or $task.repeat -ne $row.repeat -or $task.variant -ne $row.variant -or $task.suite -ne $row.suite -or $row.interrupted -or $s.error_message){throw "$loc identity"}
        $j=0.5*$v.area_um2/$b.area_um2+0.3*$v.delay_ps/$b.delay_ps
        if ([Math]::Abs($row.score-$j) -gt 0.00000501 -or $row.score -ne $v.score_j -or $row.tokens -ne $s.tokens.total_tokens -or $row.elapsed -ne $s.elapsed_seconds -or $v.delivered_is_gold -ne $row.gold -or $v.proof_scope -ne $row.scope) {throw "$loc metrics"}
        $orig=$v.delivered_rtl_path -replace '^/mnt/c/workspace/EDA/', ''
        $rtl=[System.IO.File]::ReadAllText("$loc/optimized.v").Replace("`r`n","`n").Trim()
        $original=[System.IO.File]::ReadAllText($orig).Replace("`r`n","`n").Trim()
        if ($original -cne $rtl){throw "rtl $loc"}
        $hash=(Get-FileHash "$loc/optimized.v").Hash.ToLowerInvariant()
        $passed=@($v.attempts | Where-Object passed).Count
        if ($row.attempts -ne $v.attempts.Count -or $passed -ne $row.passed -or ($row.gold -and $passed) -or (!$row.gold -and $passed -ne 1)){throw "pass $loc"}
        $manual=$null
        if ($batch -eq "v22_live_full_ad_r1" -and $row.suite -eq 'public') {
            $mc = (Get-Content -Raw output/manual_opt_public/eval/summary.json -Encoding utf8 | ConvertFrom-Json).cases | Where-Object id -eq $c
            $manual = .5*$mc.candidate_metrics.area_um2/$b.area_um2 + .3*$mc.candidate_metrics.delay_ps/$b.delay_ps
        }
        [pscustomobject]@{batch=$batch;variant=$row.variant;suite=$row.suite;n=$row.repeat;id=$c;gold=$row.gold;J=$v.score_j;recalc=$j;manual_default_J=$manual;base_area_um2=$b.area_um2;base_delay_ps=$b.delay_ps;area_um2=$v.area_um2;delay_ps=$v.delay_ps;area_pct=100*($v.area_um2/$b.area_um2-1);delay_pct=100*($v.delay_ps/$b.delay_ps-1);tokens=$row.tokens;seconds=$row.elapsed;est_cny=$s.tokens.est_cost_cny;checks=$row.attempts;passed=$passed;status=$v.overall_status;proof=$v.verify_status;scope=$v.proof_scope;sha256=$hash;source="$loc/summary.json"}
    }
}
$csv = $rows | ConvertTo-Csv
[System.IO.File]::WriteAllText((Join-Path $PSScriptRoot "deliveries.csv"),(($csv -join "`n")+"`n"),[System.Text.UTF8Encoding]::new($false))
Write-Output "Checked $($rows.Count) records."
