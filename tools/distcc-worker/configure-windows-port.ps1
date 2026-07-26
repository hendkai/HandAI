$ErrorActionPreference = "Stop"
$wslAddress = "192.168.143.139"
$buildClient = "192.168.178.107"

netsh interface portproxy delete v4tov4 listenaddress=0.0.0.0 listenport=3632 2>$null
netsh interface portproxy add v4tov4 `
    listenaddress=0.0.0.0 listenport=3632 `
    connectaddress=$wslAddress connectport=3632

Get-NetFirewallRule -DisplayName "HandAI distcc WSL" `
    -ErrorAction SilentlyContinue | Remove-NetFirewallRule
New-NetFirewallRule -DisplayName "HandAI distcc WSL" `
    -Direction Inbound -Action Allow -Protocol TCP -LocalPort 3632 `
    -RemoteAddress $buildClient
