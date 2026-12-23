# Fixed WinRT speech worker. Text is JSON on stdin, never PowerShell source or SSML.
$ErrorActionPreference = 'Stop'
[Console]::InputEncoding = [Text.UTF8Encoding]::new($false)
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
$synth = $null
$speech = $null
$reader = $null
$memory = $null
$player = $null
try {
    Add-Type -AssemblyName System.Runtime.WindowsRuntime
    $job = [Console]::In.ReadToEnd() | ConvertFrom-Json
    $voices = @([Windows.Media.SpeechSynthesis.SpeechSynthesizer,Windows.Media.SpeechSynthesis,ContentType=WindowsRuntime]::AllVoices)
    if ($job.action -eq 'voices') {
        $result = @($voices | ForEach-Object { @{name=$_.DisplayName; language=$_.Language} })
        ConvertTo-Json -InputObject $result -Compress
        exit 0
    }
    if ($job.action -notin @('speak','render') -or $job.text -isnot [string] -or $job.text.Length -gt 500 -or $job.text.Length -lt 1) {
        throw 'Invalid speech job'
    }
    $selected = @($voices | Where-Object { $_.DisplayName -ceq $job.voice })
    if ($selected.Count -ne 1) { throw 'Voice is unavailable' }
    $asTask = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
        $_.Name -eq 'AsTask' -and $_.IsGenericMethodDefinition -and $_.GetGenericArguments().Count -eq 1 -and
        $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
    } | Select-Object -First 1
    function Await-Result($operation, [Type]$resultType) {
        $task = $asTask.MakeGenericMethod($resultType).Invoke($null, @($operation))
        $task.Wait()
        return ,$task.Result
    }
    $synth = [Windows.Media.SpeechSynthesis.SpeechSynthesizer]::new()
    $synth.Voice = $selected[0]
    $speechType = [Windows.Media.SpeechSynthesis.SpeechSynthesisStream,Windows.Media.SpeechSynthesis,ContentType=WindowsRuntime]
    $speech = Await-Result ($synth.SynthesizeTextToStreamAsync($job.text)) $speechType
    if ($speech.Size -lt 44 -or $speech.Size -gt 10000000) { throw 'Invalid speech audio size' }
    $reader = [Windows.Storage.Streams.DataReader,Windows.Storage.Streams,ContentType=WindowsRuntime]::new($speech.GetInputStreamAt(0))
    $loaded = Await-Result ($reader.LoadAsync([uint32]$speech.Size)) ([uint32])
    if ($loaded -ne $speech.Size) { throw 'Incomplete speech stream' }
    $audio = New-Object byte[] ([int]$speech.Size)
    $reader.ReadBytes($audio)
    if ($job.action -eq 'speak') {
        $memory = [IO.MemoryStream]::new($audio, $false)
        $player = [System.Media.SoundPlayer]::new($memory)
        $player.PlaySync()
    }
    @{bytes=$audio.Length; voice=$selected[0].DisplayName; language=$selected[0].Language} | ConvertTo-Json -Compress
} catch {
    [Console]::Error.WriteLine('Windows speech failed.')
    exit 1
} finally {
    foreach ($resource in @($player,$memory,$reader,$speech,$synth)) {
        if ($null -ne $resource) { $resource.Dispose() }
    }
}
