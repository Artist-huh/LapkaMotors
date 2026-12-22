param([switch]$Tests)
$ErrorActionPreference = 'Stop'
function Invoke-BuildTool {
    param([string]$Tool)
    & $Tool @args
    if ($LASTEXITCODE -ne 0) { throw "$Tool failed ($LASTEXITCODE)" }
}
Push-Location -LiteralPath $PSScriptRoot
$previousPass = $env:LAPKA_PASS
try {
    $bin = 'tools/jdk/bin'
    $bt = 'tools/build-tools'
    $sdk = 'tools/android.jar'
    $keys = Join-Path $env:LOCALAPPDATA 'LapkaMotors/Signing'
    $out = 'build'
    New-Item -ItemType Directory -Force -Path $out, 'release' | Out-Null
    $tmp = "build/" + [guid]::NewGuid().ToString('N')
    New-Item -ItemType Directory -Path "$tmp/classes","$tmp/dex" -Force | Out-Null
    $pass = Get-Content -LiteralPath "$keys/signing.dpapi" | ConvertTo-SecureString
    $env:LAPKA_PASS = ([pscredential]::new('local',$pass)).GetNetworkCredential().Password
    Invoke-BuildTool "$bin/javac.exe" -encoding UTF-8 --release 8 -classpath "$sdk;libs/bcrypt.jar;libs/bytes.jar" -d "$tmp/classes" src/MainActivity.java src/LocalStore.java
    Invoke-BuildTool "$bin/jar.exe" cf "$tmp/main.jar" -C "$tmp/classes" .
    function New-SignedPackage($dir, $file) {
        Invoke-BuildTool "$bin/jar.exe" uf "$dir/raw.apk" -C "$dir/dex" classes.dex
        Invoke-BuildTool "$bt/zipalign.exe" -f 4 "$dir/raw.apk" "$dir/aligned.apk"
        Invoke-BuildTool "$bin/java.exe" -jar "$bt/lib/apksigner.jar" sign --ks "$keys/lapka.jks" --ks-pass env:LAPKA_PASS --v4-signing-enabled false --out "$dir/signed.apk" "$dir/aligned.apk"
        Invoke-BuildTool "$bin/java.exe" -jar "$bt/lib/apksigner.jar" verify --verbose "$dir/signed.apk"
        Invoke-BuildTool "$bt/zipalign.exe" -c 4 "$dir/signed.apk"
        Copy-Item -LiteralPath "$dir/signed.apk" -Destination $file -Force
        Write-Host "OK  $file"
    }
    Invoke-BuildTool "$bin/java.exe" -cp "$bt/lib/d8.jar" com.android.tools.r8.D8 --min-api 26 --lib $sdk --output "$tmp/dex" "$tmp/main.jar" libs/bcrypt.jar libs/bytes.jar
    Invoke-BuildTool "$bt/aapt2.exe" compile --dir res -o "$tmp/res.zip"
    Invoke-BuildTool "$bt/aapt2.exe" link -I $sdk --manifest AndroidManifest.xml -A assets -o "$tmp/raw.apk" "$tmp/res.zip"
    New-SignedPackage $tmp 'build/LapkaMotors.apk'
    if ($Tests) {
        $test = "$tmp/qa"
        New-Item -ItemType Directory -Force -Path "$test/classes","$test/dex" | Out-Null
        Invoke-BuildTool "$bin/javac.exe" -encoding UTF-8 --release 8 -classpath "$sdk;$tmp/main.jar;libs/bcrypt.jar;libs/bytes.jar" -d "$test/classes" tests/Check.java
        Invoke-BuildTool "$bin/jar.exe" cf "$test/test.jar" -C "$test/classes" .
        Invoke-BuildTool "$bin/java.exe" -cp "$bt/lib/d8.jar" com.android.tools.r8.D8 --min-api 26 --lib $sdk --classpath "$tmp/main.jar" --output "$test/dex" "$test/test.jar"
        Invoke-BuildTool "$bt/aapt2.exe" link -I $sdk --manifest tests/AndroidManifest.xml -o "$test/raw.apk"
        New-SignedPackage $test 'build/qa.apk'
    }
    Remove-Item -LiteralPath $tmp -Recurse -Force
} finally {
    $env:LAPKA_PASS = $previousPass
    Pop-Location
}

