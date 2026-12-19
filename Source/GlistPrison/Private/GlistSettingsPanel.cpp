#include "GlistSettingsPanel.h"
#include "GlistCharacter.h"
#include "GlistGameplaySettings.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Engine/Texture2D.h"
#include "Brushes/SlateRoundedBoxBrush.h"
#include "Rendering/DrawElements.h"
#include "Widgets/SCompoundWidget.h"
#include "Widgets/SLeafWidget.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Layout/SConstraintCanvas.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Input/SSlider.h"
#include "Widgets/Text/STextBlock.h"
#include "Styling/CoreStyle.h"

namespace
{
constexpr float RowY[]={234,276,318,360,464,506,616,658};
const FLinearColor SettingsInk(.60f,.57f,.50f,1);
struct FSettingGlyph {FSlateBrush Brush;FVector2D Position,Size;int32 Page=-1,Tab=-1;};

class SSettingsArtwork final : public SLeafWidget
{
public:
 SLATE_BEGIN_ARGS(SSettingsArtwork){} SLATE_END_ARGS()
 void Construct(const FArguments&,const TArray<FSettingGlyph>& InGlyphs,const FSlateBrush& InHighlight)
 {Glyphs=InGlyphs;Highlight=InHighlight;SetVisibility(EVisibility::HitTestInvisible);}
 int32 Selected=-1,Page=0;
 void SetPage(int32 InPage)
 {
  Page=InPage;
  for(const auto& Glyph:Glyphs)if(Glyph.Tab>=0)
   if(auto* MID=Cast<UMaterialInstanceDynamic>(Glyph.Brush.GetResourceObject()))
    MID->SetVectorParameterValue(TEXT("Ink"),Glyph.Tab==Page?FLinearColor(.004f,.004f,.003f,1):FLinearColor(.48f,.46f,.41f,1));
  Invalidate(EInvalidateWidgetReason::Paint);
 }
 virtual FVector2D ComputeDesiredSize(float) const override{return FVector2D(1672,941);}
 virtual int32 OnPaint(const FPaintArgs&,const FGeometry& G,const FSlateRect&,FSlateWindowElementList& Draw,int32 L,const FWidgetStyle& Style,bool) const override
 {
  const FLinearColor Tint=Style.GetColorAndOpacityTint();
  auto Box=[&](const FSlateBrush& B,FVector2D P,FVector2D Size,FLinearColor C)
  {FSlateDrawElement::MakeBox(Draw,L,G.ToPaintGeometry(Size,FSlateLayoutTransform(P)),&B,ESlateDrawEffect::None,C*Tint);};
  Box(Highlight,{110,213+58.f*Page},{330,53},FLinearColor::White);
  if(Selected>=0)Box(*FCoreStyle::Get().GetBrush("WhiteBrush"),{498,RowY[Selected]},{894,42},FLinearColor(1,1,1,.028f));
  for(const auto& Glyph:Glyphs)if(Glyph.Page<0||Glyph.Page==Page)Box(Glyph.Brush,Glyph.Position,Glyph.Size,FLinearColor::White);
  auto Line=[&](FVector2D A,FVector2D B,float Opacity,float Thickness=1.f)
  {FSlateDrawElement::MakeLines(Draw,L+1,G.ToPaintGeometry(),{A,B},ESlateDrawEffect::None,FLinearColor(.55f,.52f,.45f,Opacity)*Tint,true,Thickness);};
  Line({498,175},{1392,175},.8f);Line({110,830},{440,830},.35f);
  for(int32 R=0;R<(Page==1?2:8);++R)
  {
   const float Y=RowY[R];Line({498,Y+39},{1392,Y+39},.23f);
   if(Page==1||R==6)continue;
   Line({1127,Y+12},{1121,Y+19},.9f,1.7f);Line({1121,Y+19},{1127,Y+26},.9f,1.7f);
   Line({1352,Y+12},{1358,Y+19},.9f,1.7f);Line({1358,Y+19},{1352,Y+26},.9f,1.7f);
  }
  return L+2;
 }
private:TArray<FSettingGlyph> Glyphs;FSlateBrush Highlight;
};

class SGlistSettingsPanel final : public SCompoundWidget
{
public:
 SLATE_BEGIN_ARGS(SGlistSettingsPanel){} SLATE_END_ARGS()
 void Construct(const FArguments&,AGlistCharacter* InOwner,const TArray<FSettingGlyph>& Glyphs,const FSlateBrush& Highlight,FSimpleDelegate InBack)
 {
  Owner=InOwner;Back=InBack;
  ButtonStyle=FButtonStyle().SetNormal(FSlateNoResource()).SetHovered(FSlateNoResource()).SetPressed(FSlateNoResource());
  const FSlateRoundedBoxBrush Bar(FLinearColor(.19f,.18f,.155f,1),2.5f);
  const FSlateRoundedBoxBrush Thumb(FLinearColor(.73f,.69f,.59f,1),2.f,FLinearColor(.11f,.10f,.08f,1),1.f);
  SliderStyle=FSliderStyle().SetNormalBarImage(Bar).SetHoveredBarImage(Bar).SetDisabledBarImage(Bar)
   .SetNormalThumbImage(Thumb).SetHoveredThumbImage(Thumb).SetDisabledThumbImage(Thumb).SetBarThickness(5);
  SliderStyle.NormalThumbImage.ImageSize=FVector2D(9,24);SliderStyle.HoveredThumbImage.ImageSize=FVector2D(9,24);
  auto CommonCanvas=SNew(SConstraintCanvas);
  auto GameplayCanvas=SNew(SConstraintCanvas).Visibility_Lambda([this]{return Page==0?EVisibility::SelfHitTestInvisible:EVisibility::Collapsed;});
  auto AudioCanvas=SNew(SConstraintCanvas).Visibility_Lambda([this]{return Page==1?EVisibility::SelfHitTestInvisible:EVisibility::Collapsed;});
  auto Canvas=GameplayCanvas;
  auto Place=[&](float X,float Y,float W,float H,TSharedRef<SWidget> Widget)
  {Canvas->AddSlot().Anchors(FAnchors(0,0)).Alignment(FVector2D::ZeroVector).Offset(FMargin(X,Y,W,H))[Widget];};
  for(int32 R=0;R<8;++R)
  {
   if(R!=6)
   {
    Place(498,RowY[R],605,39,Button([this,R]{Select(R);Change(R,1);},[this,R]{Select(R);}));
    Place(1103,RowY[R],43,39,Button([this,R]{Select(R);Change(R,-1);},[this,R]{Select(R);}));
    Place(1146,RowY[R],185,39,Button([this,R]{Select(R);Change(R,1);},[this,R]{Select(R);}));
    Place(1331,RowY[R],52,39,Button([this,R]{Select(R);Change(R,1);},[this,R]{Select(R);}));
    Place(1146,RowY[R]+3,185,32,SNew(STextBlock).Text_Lambda([this,R]{return FText::FromString(Value(R));})
     .Font(FCoreStyle::GetDefaultFontStyle("Regular",16)).ColorAndOpacity(SettingsInk).Justification(ETextJustify::Center).Visibility(EVisibility::HitTestInvisible));
   }
  }
  Place(1097,RowY[6],239,39,SNew(SSlider).Style(&SliderStyle).MinValue(70).MaxValue(110).StepSize(1).MouseUsesStep(true).IsFocusable(false)
   .Value_Lambda([]{return UGlistGameplaySettings::Get()->FieldOfView;})
   .OnMouseCaptureBegin_Lambda([this]{Select(6);})
   .OnValueChanged_Lambda([this](float V){UGlistGameplaySettings::Get()->FieldOfView=FMath::RoundToFloat(V);Apply(false);})
   .OnMouseCaptureEnd_Lambda([]{UGlistGameplaySettings::Get()->SaveConfig();}));
  Place(1350,RowY[6]+3,40,32,SNew(STextBlock).Text_Lambda([]{return FText::AsNumber(FMath::RoundToInt(UGlistGameplaySettings::Get()->FieldOfView));})
   .Font(FCoreStyle::GetDefaultFontStyle("Regular",16)).ColorAndOpacity(SettingsInk).Justification(ETextJustify::Right).Visibility(EVisibility::HitTestInvisible));
  Canvas=AudioCanvas;
  auto Label=[&](float X,float Y,float W,const TCHAR* Text,int32 Size)
  {Place(X,Y,W,34,SNew(STextBlock).Text(FText::FromString(Text)).Font(FCoreStyle::GetDefaultFontStyle("Regular",Size))
   .ColorAndOpacity(SettingsInk).Visibility(EVisibility::HitTestInvisible));};
  Label(497,118,300,TEXT("AUDIO"),24);
  Label(498,201,300,TEXT("VOLUME"),13);
  Label(512,241,300,TEXT("Music"),18);
  Label(512,283,300,TEXT("Sound effects"),18);
  Label(512,335,800,TEXT("Footsteps, keypad and interaction sounds"),13);
  for(int32 R=0;R<2;++R)
  {
   Place(850,RowY[R],486,39,SNew(SSlider).Style(&SliderStyle).MinValue(0).MaxValue(1).StepSize(.01f).MouseUsesStep(true).IsFocusable(false)
    .Value_Lambda([this,R]{return AudioValue(R);})
    .OnMouseCaptureBegin_Lambda([this,R]{Select(R);})
    .OnValueChanged_Lambda([this,R](float V){SetAudio(R,V,false);})
    .OnMouseCaptureEnd_Lambda([]{UGlistGameplaySettings::Get()->SaveConfig();}));
   Place(1344,RowY[R]+3,62,32,SNew(STextBlock).Text_Lambda([this,R]{return FText::FromString(FString::Printf(TEXT("%d%%"),FMath::RoundToInt(AudioValue(R)*100)));})
    .Font(FCoreStyle::GetDefaultFontStyle("Regular",16)).ColorAndOpacity(SettingsInk).Justification(ETextJustify::Right).Visibility(EVisibility::HitTestInvisible));
  }
  Canvas=CommonCanvas;
  for(int32 Tab=0;Tab<4;++Tab)Place(110,213+58*Tab,330,53,Button([this,Tab]{if(Tab<2)ShowPage(Tab);},
   [this]{Artwork->Selected=-1;Artwork->Invalidate(EInvalidateWidgetReason::Paint);}));
  Place(110,843,106,38,Button([this]{Back.ExecuteIfBound();},[]{}));
  Place(247,843,200,38,Button([this]{Reset();},[]{}));
  ChildSlot[SNew(SOverlay)+SOverlay::Slot()[SAssignNew(Artwork,SSettingsArtwork,Glyphs,Highlight)]
   +SOverlay::Slot()[GameplayCanvas]+SOverlay::Slot()[AudioCanvas]+SOverlay::Slot()[CommonCanvas]];
 }
 virtual bool SupportsKeyboardFocus() const override{return true;}
 virtual FReply OnKeyDown(const FGeometry&,const FKeyEvent& E) override
 {
  const auto K=E.GetKey();
  if(K==EKeys::Escape&&!E.IsRepeat())Back.ExecuteIfBound();
  else if(K==EKeys::R&&!E.IsRepeat())Reset();
  else if(K==EKeys::Tab&&!E.IsRepeat())ShowPage(1-Page);
  else if(K==EKeys::Up||K==EKeys::W)Select((Selected+(Page==1?1:7))%(Page==1?2:8));
  else if(K==EKeys::Down||K==EKeys::S)Select((Selected+1)%(Page==1?2:8));
  else if(K==EKeys::Left||K==EKeys::A)Change(Selected,-1);
  else if(K==EKeys::Right||K==EKeys::D||K==EKeys::Enter)Change(Selected,1);
  return FReply::Handled();
 }
private:
 TSharedRef<SWidget> Button(TFunction<void()> Click,TFunction<void()> Hover)
 {
  return SNew(SButton).ButtonStyle(&ButtonStyle).IsFocusable(false).ContentPadding(0)
   .OnHovered_Lambda([Hover]{Hover();}).OnClicked_Lambda([Click]{Click();return FReply::Handled();});
 }
 void Select(int32 R){Selected=R;Artwork->Selected=R;Artwork->Invalidate(EInvalidateWidgetReason::Paint);}
 void ShowPage(int32 P){Page=P;Artwork->SetPage(P);Select(0);}
 float AudioValue(int32 R) const{const auto* S=UGlistGameplaySettings::Get();return R==0?S->MusicVolume:S->EffectsVolume;}
 void SetAudio(int32 R,float V,bool Save)
 {
  auto* S=UGlistGameplaySettings::Get();
  (R==0?S->MusicVolume:S->EffectsVolume)=FMath::Clamp(FMath::RoundToFloat(V*100)/100,0.f,1.f);
  Apply(Save);
 }
 FString Value(int32 R) const
 {
  const auto* S=UGlistGameplaySettings::Get();
  static const TCHAR* Languages[]={TEXT("Русский"),TEXT("English"),TEXT("Français"),TEXT("Deutsch"),TEXT("Español"),TEXT("Polski"),TEXT("Українська")};
  static const TCHAR* Sizes[]={TEXT("Small"),TEXT("Medium"),TEXT("Large")};
  switch(R){case 0:return Languages[S->Language];case 1:return S->bSubtitles?TEXT("On"):TEXT("Off");case 2:return Sizes[S->SubtitleSize];
   case 3:return S->bTutorials?TEXT("On"):TEXT("Off");case 4:return S->bHUD?TEXT("On"):TEXT("Off");case 5:return S->bCrosshair?TEXT("On"):TEXT("Off");
   case 7:return S->bCameraShake?TEXT("On"):TEXT("Off");default:return FString();}
 }
 void Change(int32 R,int32 D)
 {
  if(Page==1){SetAudio(R,AudioValue(R)+D*.01f,true);return;}
  auto* S=UGlistGameplaySettings::Get();
  switch(R){case 0:S->Language=(S->Language+D+7)%7;break;case 1:S->bSubtitles=!S->bSubtitles;break;case 2:S->SubtitleSize=(S->SubtitleSize+D+3)%3;break;
   case 3:S->bTutorials=!S->bTutorials;break;case 4:S->bHUD=!S->bHUD;break;case 5:S->bCrosshair=!S->bCrosshair;break;
   case 6:S->FieldOfView=FMath::Clamp(S->FieldOfView+D,70.f,110.f);break;case 7:S->bCameraShake=!S->bCameraShake;break;default:return;}
  Apply(true);
 }
 void Apply(bool Save){if(Owner.IsValid())Owner->ApplyLocalGameplaySettings();if(Save)UGlistGameplaySettings::Get()->SaveConfig();}
 void Reset(){if(Page==1)UGlistGameplaySettings::Get()->ResetAudio();else UGlistGameplaySettings::Get()->ResetGameplay();Apply(false);}
 TWeakObjectPtr<AGlistCharacter> Owner;FSimpleDelegate Back;TSharedPtr<SSettingsArtwork> Artwork;
 FButtonStyle ButtonStyle;FSliderStyle SliderStyle;int32 Selected=0,Page=0;
};
}

TSharedRef<SWidget> MakeGlistSettingsPanel(AGlistCharacter* Owner,UTexture2D* Texture,UMaterialInterface* Material,
 const FSlateBrush& Highlight,TArray<TObjectPtr<UMaterialInstanceDynamic>>& Resources,FSimpleDelegate Back)
{
 TArray<FSettingGlyph> Glyphs;
 auto Add=[&](float X,float Y,float W,float H,float DX,float DY,float Mode=0.f,int32 Page=-1,int32 Tab=-1)
 {
  auto* MID=UMaterialInstanceDynamic::Create(Material,Owner);Resources.Add(MID);
  MID->SetTextureParameterValue(TEXT("Atlas"),Texture);
  MID->SetVectorParameterValue(TEXT("Rect"),FLinearColor(X/1671.f,Y/941.f,W/1671.f,H/941.f));
  MID->SetScalarParameterValue(TEXT("Mode"),Mode);MID->SetVectorParameterValue(TEXT("Ink"),FLinearColor(.48f,.46f,.41f,1));
  if(Mode==1)MID->SetVectorParameterValue(TEXT("Ink"),FLinearColor(.004f,.004f,.003f,1));
  FSettingGlyph G;G.Brush.SetResourceObject(MID);G.Brush.DrawAs=ESlateBrushDrawType::Image;G.Brush.ImageSize=FVector2D(W,H);G.Position={DX,DY};G.Size={W,H};G.Page=Page;G.Tab=Tab;Glyphs.Add(G);
 };
 Add(110,111,218,43,110,111);Add(497,118,190,37,497,118,0,0);
 Add(132,224,190,34,132,224,1,-1,0);Add(132,281,165,33,132,281,0,-1,1);Add(132,339,180,34,132,339,0,-1,2);Add(132,397,190,34,132,397,0,-1,3);
 Add(498,201,140,23,498,201,0,0);Add(498,472,80,23,498,430,0,0);Add(498,655,150,23,498,579,0,0);
 Add(512,241,140,29,512,241,0,0);Add(512,282,150,29,512,283,0,0);Add(512,324,180,29,512,325,0,0);Add(512,407,180,29,512,367,0,0);
 Add(512,510,165,29,512,471,0,0);Add(512,551,145,29,512,513,0,0);Add(512,693,180,29,512,623,0,0);Add(512,734,165,29,512,665,0,0);
 Add(110,848,105,29,110,848);Add(247,848,169,29,247,848);
 return SNew(SGlistSettingsPanel,Owner,Glyphs,Highlight,Back);
}
