param([string]$Managed,[string]$Helper,[string]$OutputFile,[string]$Cecil,[string]$SourceFile)
$ErrorActionPreference='Stop'
Add-Type -Path $Cecil
$source=if($SourceFile){$SourceFile}else{Join-Path $Managed 'Assembly-CSharp.dll'}
$sha=[Security.Cryptography.SHA256]::Create()
try { $hash=[BitConverter]::ToString($sha.ComputeHash([IO.File]::ReadAllBytes($source))).Replace('-','') }
finally { $sha.Dispose() }
if($hash -ne '5E7C997A814D4CD88D9510AD019700488E6850417592B863114FEACDECF734FD'){throw 'Unknown game assembly'}
$resolver=New-Object Mono.Cecil.DefaultAssemblyResolver
$resolver.AddSearchDirectory($Managed)
$params=New-Object Mono.Cecil.ReaderParameters
$params.AssemblyResolver=$resolver
$m=[Mono.Cecil.AssemblyDefinition]::ReadAssembly($source,$params).MainModule
$h=[Mono.Cecil.AssemblyDefinition]::ReadAssembly($Helper,$params).MainModule.GetType('OfficeRussian')
$hook=$m.ImportReference(($h.Methods | Where-Object Name -eq 'PrepareLocalizedText'))
$f=$m.GetType('LuXuan.UI.LocalizedText_TextMeshProUGUI').Methods | Where-Object Name -eq 'SetTextProperties'
$il=$f.Body.GetILProcessor()
$ret=$f.Body.Instructions[-1]
if($ret.OpCode.Name -ne 'ret' -or $ret.Offset -ne 108){throw 'Unexpected method'}
# Keep the existing branch to the old return instruction intact.
$ret.OpCode=[Mono.Cecil.Cil.OpCodes]::Ldarg_0
$il.Append($il.Create([Mono.Cecil.Cil.OpCodes]::Call,$hook))
$il.Append($il.Create([Mono.Cecil.Cil.OpCodes]::Ret))
$m.Write($OutputFile)
$m.Dispose()
