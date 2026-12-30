using System;
using System.IO;
using System.Text;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Localization;
using UnityEngine.Localization.Settings;
using UnityEngine.Localization.Tables;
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
   provider.AddLocale(ru); FontSetup(); LoadThinPixel();
   TMPro_EventManager.TEXT_CHANGED_EVENT.Remove(TextChanged);
   TMPro_EventManager.TEXT_CHANGED_EVENT.Add(TextChanged);
   Canvas.preWillRenderCanvases -= ApplySpacing;
   Canvas.preWillRenderCanvases += ApplySpacing;
   Debug.Log("OfficeRussian registered "+text.Count);
  }catch(Exception e){Debug.LogException(e);}
 }
 public static Locale Source(Locale locale){
  return locale!=null && locale.Identifier.Code=="ru" && english!=null ? english : locale;
 }
 static bool IsRussian(){
  var op=LocalizationSettings.SelectedLocaleAsync;
  return op.IsValid() && op.IsDone && op.Result!=null && op.Result.Identifier.Code=="ru";
 }
 public static string GetSpeakerOverride(TableReference table, TableEntryReference entry){
  switch(entry.KeyId){
   // fake_ceremony_sex_029 begins Ann's whispered request.
   case 83374280525271068L:
    return table.TableCollectionNameGuid==new Guid("3bdb0ee7efa6dc4419cca377b74860ec")
     && IsRussian() ? "AnnShimizu" : null;
   // Ichika_footjob_57 is first-person narration between Ichika's lines.
   case 1182527180907L:
    return table.TableCollectionNameGuid==new Guid("411173680cee0624497721d402bdf6a4")
     && IsRussian() ? "Narration" : null;
   default: return null;
  }
 }
 public static string Translate(string value){
  if(text==null || string.IsNullOrEmpty(value) || !IsRussian())return value;
  string result;
  return text.TryGetValue(value,out result)?result:value;
 }
 // TMP spacing is measured in hundredths of the current font size.
 sealed class Spacing {
  public float words, letters;
  public TMP_FontAsset original;
  public Material material;
 }
 static readonly System.Runtime.CompilerServices.ConditionalWeakTable<TMP_Text,Spacing> adjusted =
  new System.Runtime.CompilerServices.ConditionalWeakTable<TMP_Text,Spacing>();
 static readonly HashSet<TMP_Text> dirty = new HashSet<TMP_Text>();
 static readonly List<TMP_Text> pending = new List<TMP_Text>();
 static void TextChanged(UnityEngine.Object target) {
  var label = target as TMP_Text;
  if(label != null) dirty.Add(label);
 }
 static void ApplySpacing() {
  // TMP fires TEXT_CHANGED_EVENT inside its mesh rebuild. Wait until the
  // next canvas pass so changing layout does not re-enter the rebuild.
  if(dirty.Count == 0) return;
  pending.AddRange(dirty);
  dirty.Clear();
  bool russian = IsRussian();
  foreach(var label in pending) {
   if(label == null) continue;
   try { UpdateSpacing(label,russian); }
   catch(Exception e) { Debug.LogException(e); }
  }
  pending.Clear();
 }
 sealed class Layout {
  public Vector4 margin;
  public TextWrappingModes wrap;
  public bool auto;
  public float min, max, size;
  public int mode;
 }
 static readonly System.Runtime.CompilerServices.ConditionalWeakTable<TMP_Text,Layout> layouts =
  new System.Runtime.CompilerServices.ConditionalWeakTable<TMP_Text,Layout>();
 static int MenuMode(string caption) {
  switch(caption) {
   case "Продолжить": case "Новая игра": case "Загрузить игру":
   case "Настройки": case "Галерея": case "Авторы": case "Выход": return 1;
   case "Наш сервер в Discord": case "В список желаемого": return 2;
   case "Портфель": case "Расследование": case "Понедельник": case "Вторник":
   case "Среда": case "Четверг": case "Пятница": case "Суббота": case "Воскресенье": return 3;
   default: return 0;
  }
 }
 static void FitMenu(TMP_Text label,int mode) {
  Layout l;
  if(layouts.TryGetValue(label,out l)) {
   if(mode==l.mode) return;
   label.margin=l.margin;
   label.textWrappingMode=l.wrap;
   label.enableAutoSizing=l.auto;
   label.fontSizeMin=l.min;
   label.fontSizeMax=l.max;
   if(!l.auto) label.fontSize=l.size;
   layouts.Remove(label);
  }
  if(mode==0) return;
  l=new Layout { mode=mode, margin=label.margin, wrap=label.textWrappingMode,
   size=label.fontSize, auto=label.enableAutoSizing, min=label.fontSizeMin, max=label.fontSizeMax };
  layouts.Add(label,l);
  // Grow into the empty side of the title screen without moving the buttons.
  var margin=l.margin;
  float width=label.rectTransform.rect.width;
  if(mode==1 && label.horizontalAlignment==HorizontalAlignmentOptions.Left)
   margin.z-=width*0.60f;
  if(mode==2 && label.horizontalAlignment==HorizontalAlignmentOptions.Right)
   margin.x-=width*0.45f;
  label.margin=margin;
  label.textWrappingMode=TextWrappingModes.NoWrap;
  float limit=l.auto && l.max>0 ? l.max : l.size;
  label.fontSizeMax=limit;
  label.fontSizeMin=limit*0.45f;
  label.enableAutoSizing=true;
 }

 static TMP_FontAsset thin;
 static void LoadThinPixel() {
  if(thin!=null) return;
  try {
   string path=Path.Combine(Application.dataPath,"thin_pixel-7.ttf");
   if(!File.Exists(path)) return;
   var asset=TMP_FontAsset.CreateFontAsset(path,0,100,10,
    UnityEngine.TextCore.LowLevel.GlyphRenderMode.SDFAA,1024,1024);
   if(asset==null) return;
   asset.name="Thin Pixel-7 RU";
   asset.hideFlags=HideFlags.HideAndDontSave;
   asset.TryAddCharacters("АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯабвгдеёжзийклмнопрстуфхцчшщъыьэюя ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789«»„“!?…—.,:;-");
   if(!asset.HasCharacter('Я') || !asset.HasCharacter('ё')) {
    Debug.LogWarning("OfficeRussian Thin Pixel-7 missing Cyrillic"); return;
   }
   // 7 pixel capitals on a 20 pixel em. Keep the UI line box compact.
   var face=asset.faceInfo;
   face.scale=1.6f;
   face.ascentLine=47f;
   face.descentLine=-13f;
   face.lineHeight=62.5f;
   asset.faceInfo=face;
   thin=asset;
   Debug.Log("OfficeRussian Thin Pixel-7 ready");
  } catch(Exception e) { Debug.LogException(e); }
 }
 // Run before the typewriter caches the character positions, even if
 // the previous line was empty or the first visible glyph is punctuation.
 public static void PrepareLocalizedText(TMP_Text label) {
  if(label==null || thin==null) return;
  try {
   ApplyStyle(label,IsRussian());
  } catch(Exception e) { Debug.LogException(e); }
 }

 static void UpdateSpacing(TMP_Text label,bool russian) {
  bool use=false;
  if(russian && label.textInfo!=null) {
   var info=label.textInfo;
   for(int i=0;i<info.characterCount && i<info.characterInfo.Length;i++) {
    char c=info.characterInfo[i].character;
    if((c>='\u0400' && c<='\u04ff') || (thin!=null && c<128 && char.IsLetterOrDigit(c))) {
     use=true; break;
    }
   }
  }
  // The typewriter may temporarily clear the text or show only punctuation.
  if(russian && thin!=null && label.GetType().FullName=="LuXuan.UI.LocalizedText_TextMeshProUGUI") use=true;
  ApplyStyle(label,use);
 }
 static void ApplyStyle(TMP_Text label,bool use) {
  FitMenu(label,use ? MenuMode(label.text) : 0);
  Spacing saved;
  if(!adjusted.TryGetValue(label,out saved)) {
   if(!use) return;
   saved=new Spacing { words=label.wordSpacing, letters=label.characterSpacing };
   adjusted.Add(label,saved);
  }
  if(!use) {
   adjusted.Remove(label);
   if(thin!=null && label.font==thin && saved.original!=null) {
    label.font=saved.original;
    if(saved.material!=null) label.fontSharedMaterial=saved.material;
   }
   label.wordSpacing=saved.words;
   label.characterSpacing=saved.letters;
   return;
  }
  if(thin!=null && label.font!=thin) {
   saved.original=label.font;
   saved.material=label.fontSharedMaterial;
   label.font=thin;
   if(saved.material!=null && saved.material.shader==thin.material.shader)
    label.fontSharedMaterial=TMP_MaterialManager.GetFallbackMaterial(saved.material,thin.material);
  }
  label.wordSpacing=thin!=null ? 4f : saved.words+34f;
  label.characterSpacing=thin!=null ? 0f : saved.letters;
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


