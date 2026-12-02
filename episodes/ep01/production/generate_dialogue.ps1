param(
    [Parameter(Mandatory=$true)][string]$EpisodePath,
    [Parameter(Mandatory=$true)][string]$OutputDirectory
)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Speech
$episode = Get-Content -LiteralPath $EpisodePath -Raw | ConvertFrom-Json
$speakerSettings = @{
    richard_hayes = @{ pitch = '-18%'; rate = 'slow' }
    ethan_hayes = @{ pitch = '+8%'; rate = 'medium' }
    daniel_hayes = @{ pitch = '-10%'; rate = 'slow' }
    victoria_hayes = @{ pitch = '+3%'; rate = 'medium' }
}
$synth = [System.Speech.Synthesis.SpeechSynthesizer]::new()
$synth.SelectVoice('Microsoft Zira Desktop')
$synth.Volume = 88
$synth.Rate = 0
$index = 0
foreach ($scene in ($episode.scenes | Sort-Object order)) {
    foreach ($line in $scene.dialogue) {
        $index++
        $settings = $speakerSettings[$line.speaker_id]
        $spoken = [System.Security.SecurityElement]::Escape([string]$line.text)
        $ssml = "<speak version='1.0' xml:lang='en-US'><voice name='Microsoft Zira Desktop'><prosody pitch='$($settings.pitch)' rate='$($settings.rate)'>$spoken</prosody></voice></speak>"
        $path = Join-Path $OutputDirectory ('line-{0:D2}.wav' -f $index)
        $synth.SetOutputToWaveFile($path)
        $synth.SpeakSsml($ssml)
        $synth.SetOutputToNull()
    }
}
$synth.Dispose()
Write-Output "Synthesized $index dialogue lines with Windows speech."
