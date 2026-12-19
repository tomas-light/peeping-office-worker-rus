$ErrorActionPreference="Stop"
Add-Type -Path "$PSScriptRoot\Mono.Cecil.dll"
$g=(Get-Content "$PSScriptRoot\..\game.txt" -Raw).Trim()
$source="$g\PeepingHG2_Data\Managed\Unity.Localization.dll.before-ru.bak"
if ((Get-FileHash $source).Hash -ne "1E8F9A0C9F1DC011E1338BCED4C64D6ED8194715CA0FBF782540DD6D76055D7E"){throw "Version mismatch"}
$m=[Mono.Cecil.AssemblyDefinition]::ReadAssembly($source).MainModule
$h=[Mono.Cecil.AssemblyDefinition]::ReadAssembly("$PSScriptRoot\..\runtime\OfficeRussian.dll").MainModule.GetType("OfficeRussian")
function Get-HookMethod($name){ $m.ImportReference(($h.Methods | Where-Object Name -eq $name)) }
function Get-TargetMethod($type,$name){ ($m.Types | Where-Object Name -eq $type).Methods | Where-Object Name -eq $name }
$op=[Mono.Cecil.Cil.OpCodes]
$f=Get-TargetMethod LocalesProvider AddLocale
$p=$f.Body.GetILProcessor()
$r=$f.Body.Instructions[-1]
$p.InsertBefore($r,$p.Create($op::Ldarg_0))
$p.InsertBefore($r,$p.Create($op::Ldarg_1))
$p.InsertBefore($r,$p.Create($op::Call,(Get-HookMethod Register)))
$f=Get-TargetMethod 'LocalizedDatabase`2' GetTableAsync
$p=$f.Body.GetILProcessor()
$r=$f.Body.Instructions | Where-Object Offset -eq 103
if($r.OpCode.Name -ne 'ldc.i4.0'){throw "version"}
$r.OpCode=$op::Ldarg_2
$next=$r.Next
$p.InsertBefore($next,$p.Create($op::Call,(Get-HookMethod Source)))
$p.InsertBefore($next,$p.Create($op::Starg_S,$f.Parameters[1]))
$p.InsertBefore($next,$p.Create($op::Ldc_I4_0))
$f=Get-TargetMethod TableEntryData get_Localized
$p=$f.Body.GetILProcessor()
$p.InsertBefore($f.Body.Instructions[-1],$p.Create($op::Call,(Get-HookMethod Translate)))
$m.Write("$PSScriptRoot\..\build\Unity.Localization.dll")

