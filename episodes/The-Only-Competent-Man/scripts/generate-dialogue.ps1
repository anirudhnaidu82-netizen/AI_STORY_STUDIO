param([string]$OutputDirectory = "assets/audio")
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Speech
New-Item -ItemType Directory -Force -Path $OutputDirectory | Out-Null
$lines = @(
  @{ id='voice-01'; speaker='narrator'; pitch='+0%'; rate='medium'; text='Arjun had been in this world for six minutes.' },
  @{ id='voice-02'; speaker='mayor'; pitch='+18%'; rate='medium'; text='Ring the bell! It wakes the dragon so we can negotiate!' },
  @{ id='voice-03'; speaker='arjun'; pitch='-12%'; rate='medium'; text='The sign says, do not ring.' },
  @{ id='voice-04'; speaker='mayor'; pitch='+18%'; rate='medium'; text='Then why is it so shiny?' },
  @{ id='voice-05'; speaker='arjun'; pitch='-12%'; rate='medium'; text='Because it is a warning!' },
  @{ id='voice-06'; speaker='mayor'; pitch='+18%'; rate='medium'; text='I thought it was decoration.' },
  @{ id='voice-07'; speaker='arjun'; pitch='-12%'; rate='medium'; text='Nobody touch that bell!' },
  @{ id='voice-08'; speaker='dragon'; pitch='-28%'; rate='slow'; text='Who woke me?' },
  @{ id='voice-09'; speaker='crowd'; pitch='+24%'; rate='fast'; text='He did!' },
  @{ id='voice-10'; speaker='arjun'; pitch='-12%'; rate='medium'; text='I did not!' },
  @{ id='voice-11'; speaker='dragon'; pitch='-28%'; rate='slow'; text='Fine. Then who made the tea?' }
)
$synth = [System.Speech.Synthesis.SpeechSynthesizer]::new()
$synth.SelectVoice('Microsoft Zira Desktop')
$synth.Volume = 92
foreach ($line in $lines) {
  $spoken = [System.Security.SecurityElement]::Escape([string]$line.text)
  $ssml = "<speak version='1.0' xml:lang='en-US'><voice name='Microsoft Zira Desktop'><prosody pitch='$($line.pitch)' rate='$($line.rate)'>$spoken</prosody></voice></speak>"
  $path = Join-Path $OutputDirectory ($line.id + '.wav')
  $synth.SetOutputToWaveFile($path)
  $synth.SpeakSsml($ssml)
  $synth.SetOutputToNull()
}
$synth.Dispose()
Write-Output "Synthesized $($lines.Count) original dialogue lines with the offline Windows Zira voice."
