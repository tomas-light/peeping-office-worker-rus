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

# Resolve the speaker at display time. Both the live line and a history
# entry have a LocalizationKey, but the player can change language in between.
$op=[Mono.Cecil.Cil.OpCodes]
$actor=$m.GetType('LuXuan.DialogueSystem.DialogueActorId')
$key=$m.GetType('LuXuan.Localization.LocalizationKey')
$table=$key.Fields | Where-Object Name -eq 'Table'
$entry=$key.Fields | Where-Object Name -eq 'TableEntry'
$ctor=$actor.Methods | Where-Object { $_.IsConstructor -and $_.Parameters.Count -eq 1 -and $_.Parameters[0].ParameterType.FullName -eq 'System.String' }
$getOverride=$m.ImportReference(($h.Methods | Where-Object Name -eq 'GetSpeakerOverride'))
$useCase=$m.GetType('LuXuan.DialogueSystem.StartDialogueLineUseCase')
$attrs=[Mono.Cecil.MethodAttributes]'Assembly, Static'
$resolve=[Mono.Cecil.MethodDefinition]::new('ResolveRussianSpeaker',$attrs,$actor)
$resolve.Parameters.Add([Mono.Cecil.ParameterDefinition]::new($actor))
$resolve.Parameters.Add([Mono.Cecil.ParameterDefinition]::new($key))
$useCase.Methods.Add($resolve)
$il=$resolve.Body.GetILProcessor()
# A null override keeps the original actor (including the original object).
$original=$il.Create($op::Pop)
$il.Emit($op::Ldarg_1)
$il.Emit($op::Ldfld,$table)
$il.Emit($op::Ldarg_1)
$il.Emit($op::Ldfld,$entry)
$il.Emit($op::Call,$getOverride)
$il.Emit($op::Dup)
$il.Emit($op::Brfalse_S,$original)
$il.Emit($op::Newobj,$ctor)
$il.Emit($op::Ret)
$il.Append($original)
$il.Emit($op::Ldarg_0)
$il.Emit($op::Ret)

# Use a separate local for the display name and DialogueActor. Both history
# append paths (main game and gallery) keep the original actor argument.
$start=$useCase.Methods | Where-Object Name -eq 'StartDialogueLine'
$lineKey=$start.Parameters[1].ParameterType.Resolve().Fields | Where-Object Name -eq 'LocalizedText'
$loads=@($start.Body.Instructions | Where-Object { $_.OpCode.Name -eq 'ldarg.1' -and $_.Offset -ge 0x1a -and $_.Offset -le 0xbc })
if($loads.Count -ne 5 -or $loads[0].Next.Operand.Name -ne 'Get' -or $loads[-1].Next.Next.Operand.DeclaringType.Name -ne 'DialogueActor'){
 throw 'Unexpected live dialogue actor loads'
}
$display=[Mono.Cecil.Cil.VariableDefinition]::new($actor)
$start.Body.Variables.Add($display)
$il=$start.Body.GetILProcessor()
$il.InsertBefore($loads[0],$il.Create($op::Ldarg_1))
$il.InsertBefore($loads[0],$il.Create($op::Ldarg_2))
$il.InsertBefore($loads[0],$il.Create($op::Ldfld,$lineKey))
$il.InsertBefore($loads[0],$il.Create($op::Call,$resolve))
$il.InsertBefore($loads[0],$il.Create($op::Stloc_S,$display))
foreach($load in $loads){
 $load.OpCode=$op::Ldloc_S
 $load.Operand=$display
}

# Resolve again on every history refresh, just before ResolveSpeakerName.
$history=$m.GetType('PeepingHG2.View.PPMenuView_DialogueHistory').Methods | Where-Object Name -eq 'ResolveLocalizedTexts'
$stored=$history.Body.Instructions | Where-Object { $_.OpCode.Name -eq 'ldfld' -and $_.Operand.Name -eq 'ActorId' }
if($stored.Offset -ne 0x77 -or $stored.Previous.OpCode.Name -ne 'ldloc.3' -or $stored.Next.Next.Next.Operand.Name -ne 'ResolveSpeakerName'){
 throw 'Unexpected history actor load'
}
$historyKey=$stored.Operand.DeclaringType.Resolve().Fields | Where-Object Name -eq 'LocaleId'
$il=$history.Body.GetILProcessor()
$next=$stored.Next
$il.InsertBefore($next,$il.Create($op::Ldloc_3))
$il.InsertBefore($next,$il.Create($op::Ldfld,$historyKey))
$il.InsertBefore($next,$il.Create($op::Call,$resolve))
$m.Write($OutputFile)
$m.Dispose()
