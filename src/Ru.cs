using System;
using System.IO;
using System.Text;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Localization;
using UnityEngine.Localization.Settings;
using TMPro;
public static class OfficeRussian {
 static Locale english;
 static Dictionary<string,string> text;
 static TMP_FontAsset font;
 static string Decode(string s)=>Encoding.UTF8.GetString(Convert.FromBase64String(s));
 public static void Register(LocalesProvider provider, Locale locale){
  if(locale.Identifier.Code!="en")return;
  english=locale;
  try {
   var dict=new Dictionary<string,string>();
   foreach(var line in File.ReadAllLines(Path.Combine(Application.dataPath,"OfficeRussian.tsv"))){
    var p=line.Split('\t');dict[Decode(p[0])]=Decode(p[1]);
   }
   text=dict;
   var ru=Locale.CreateLocale("ru");
   ru.LocaleName="Русский";ru.SortOrder=999;
   provider.AddLocale(ru); FontSetup();
   Debug.Log("OfficeRussian registered "+text.Count);
  }catch(Exception e){Debug.LogException(e);}
 }
 public static Locale Source(Locale locale){
  return locale!=null && locale.Identifier.Code=="ru" && english!=null ? english : locale;
 }
 public static string Translate(string value){
  if(text==null || string.IsNullOrEmpty(value))return value;
  var op=LocalizationSettings.SelectedLocaleAsync;
  if(!op.IsValid() || !op.IsDone || op.Result==null || op.Result.Identifier.Code!="ru")return value;
  string result;
  return text.TryGetValue(value,out result)?result:value;
 }
 public static void FontSetup(){
  try{
   if(font!=null)return;
   font=TMP_FontAsset.CreateFontAsset("Arial","Regular",90);
   if(font==null){Debug.LogWarning("OfficeRussian font unavailable");return;} font.hideFlags=HideFlags.HideAndDontSave;
   TMP_Settings.fallbackFontAssets.Insert(0,font);
   Debug.Log("OfficeRussian font "+font.HasCharacter('Я',false,true));
  }catch(Exception e){Debug.LogException(e);}
 }
}


