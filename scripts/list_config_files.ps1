Get-ChildItem 'C:\Users\Administrator\.hermes-web-ui' -Force -File |
    Select-Object Name, Length, LastWriteTime |
    Sort-Object LastWriteTime -Descending |
    Select-Object -First 15 |
    Format-Table -AutoSize
