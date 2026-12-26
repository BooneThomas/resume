$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$python = if (Test-Path -LiteralPath '.\.venv\Scripts\python.exe') { '.\.venv\Scripts\python.exe' } else { 'python' }
& $python -c "from src.fonts import PINS, valid; missing = [name for name in PINS if not valid(name)]; raise SystemExit('Inter: ' + ', '.join(missing) if missing else 0)"
if ($LASTEXITCODE) { throw 'Controleer Python en assets/fonts. Zie docs/guide.md.' }
New-Item .tools -ItemType Directory -Force | Out-Null
function Get-ReleaseAsset($repo, $tag, $file) {
    $release = Invoke-RestMethod "https://api.github.com/repos/$repo/releases/tags/$tag"
    $asset = $release.assets | Where-Object name -eq $file
    if (!$asset.digest.StartsWith('sha256:')) { throw 'Geen SHA-256 bij release' }
    $path = ".tools/$file"
    curl.exe --fail --location --silent --show-error $asset.browser_download_url -o $path
    if ($LASTEXITCODE -or ('sha256:' + (Get-FileHash $path).Hash) -ne $asset.digest) { throw "Download mislukt: $file" }
    return $path
}
$tex = Get-ReleaseAsset rstudio/tinytex-releases v2026.12.04 TinyTeX-1-windows-v2026.12.04.exe
$pop = Get-ReleaseAsset oschwartz10612/poppler-windows v26.09.0-0 Release-26.09.0-0.zip
tar.exe -xf $pop -C .tools
if ($LASTEXITCODE) { throw 'Uitpakken Poppler mislukt' }
$proc = Start-Process -FilePath $tex -ArgumentList '-y' -WorkingDirectory .tools -Wait -PassThru -WindowStyle Hidden
if ($proc.ExitCode) { throw 'Uitpakken TeX Live mislukt' }
$env:Path = "$PWD\.tools\TinyTeX\bin\windows;$env:Path"
foreach ($pkg in 'enumitem','needspace') {
    curl.exe -fsSL "https://ctan.math.utah.edu/ctan/tex-archive/systems/texlive/tlnet/archive/$pkg.tar.xz" -o ".tools/$pkg.tar.xz"
    $pins = @{ enumitem='1E1C0092C3728B76356A7B106A65134D14371A9B4AA61085CD11F4CE949DCF4B'
               needspace='D5A2357C45DD01E06336375AE21A16C7705E08BC19F03F61D55CA023A8374C5B' }
    if ($LASTEXITCODE -or (Get-FileHash ".tools/$pkg.tar.xz").Hash -ne $pins[$pkg]) { throw "Controleer vernieuwd pakket $pkg" }
    tar.exe -xf ".tools/$pkg.tar.xz" -C .tools/TinyTeX/texmf-local tex
    if ($LASTEXITCODE) { throw 'Extra TeX-pakketten ontbreken' }
}
& .\.tools\TinyTeX\bin\windows\mktexlsr.exe
& .\.tools\TinyTeX\bin\windows\kpsewhich.exe enumitem.sty
& .\.tools\TinyTeX\bin\windows\fmtutil-sys.exe --byfmt lualatex
if ($LASTEXITCODE) { throw "Initialisatie mislukt" }
