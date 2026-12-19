#include "Kismet/GameplayStatics.h"
#include "Components/AudioComponent.h"
#include "Sound/SoundBase.h"
#include "Widgets/Images/SImage.h"
#include "GlistCharacter.h"
#include "GlistSettingsPanel.h"
#include "GlistGameplaySettings.h"
#include "Engine/GameViewportClient.h"
#include "Engine/LocalPlayer.h"
#include "Engine/Texture2D.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Framework/Application/SlateApplication.h"
#include "Rendering/SlateRenderer.h"
#include "Rendering/DrawElements.h"
#include "Widgets/SCompoundWidget.h"
#include "Widgets/SLeafWidget.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Layout/SBackgroundBlur.h"
#include "Widgets/Layout/SScaleBox.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SConstraintCanvas.h"
#include "Widgets/Input/SButton.h"
#include "Styling/CoreStyle.h"

namespace
{
class SPauseBackdrop final : public SLeafWidget
{
public:
 SLATE_BEGIN_ARGS(SPauseBackdrop){} SLATE_END_ARGS()
 void Construct(const FArguments&,UTexture2D* Texture){Grunge.SetResourceObject(Texture);Grunge.DrawAs=ESlateBrushDrawType::Image;SetVisibility(EVisibility::HitTestInvisible);}
 virtual FVector2D ComputeDesiredSize(float) const override{return FVector2D(1672,941);}
 virtual int32 OnPaint(const FPaintArgs&,const FGeometry& G,const FSlateRect&,FSlateWindowElementList& Draw,int32 L,const FWidgetStyle& Style,bool) const override
 {
  TArray<FSlateVertex> V;TArray<SlateIndex> I;
  const float X[]={0,190,340,470,600,700};const float A[]={1,.98f,.85f,.4f,.03f,0};
  for(int32 C=0;C<6;++C)for(int32 Y=0;Y<2;++Y)
   V.Add(FSlateVertex::Make<ESlateVertexRounding::Disabled>(G.GetAccumulatedRenderTransform(),FVector2f(X[C]*G.GetLocalSize().X/1672.f,Y*G.GetLocalSize().Y),FVector2f(C*.011f,Y),FColor(255,255,255,FMath::RoundToInt(255*A[C]*Style.GetColorAndOpacityTint().A))));
  for(int32 C=0;C<5;++C){const SlateIndex N=C*2;I.Append({N,SlateIndex(N+1),SlateIndex(N+2),SlateIndex(N+1),SlateIndex(N+3),SlateIndex(N+2)});}
  FSlateDrawElement::MakeCustomVerts(Draw,L,FSlateApplication::Get().GetRenderer()->GetResourceHandle(Grunge),V,I,nullptr,0,0);
  return L+1;
 }
private:FSlateBrush Grunge;
};

class SPauseArtwork final : public SLeafWidget
{
public:
 SLATE_BEGIN_ARGS(SPauseArtwork){} SLATE_END_ARGS()
 void Construct(const FArguments&,const TArray<FSlateBrush>& InBrushes)
 {
  Brushes=InBrushes;
  SetVisibility(EVisibility::HitTestInvisible);
 }
 int32 Selected=0;
 virtual FVector2D ComputeDesiredSize(float) const override{return FVector2D(1672,941);}
 virtual int32 OnPaint(const FPaintArgs&,const FGeometry& G,const FSlateRect&,FSlateWindowElementList& Draw,int32 L,const FWidgetStyle& Style,bool) const override
 {
  auto Box=[&](int32 B,float XPos,float YPos,float W,float H)
  {FSlateDrawElement::MakeBox(Draw,L+1,G.ToPaintGeometry(FVector2D(W,H),FSlateLayoutTransform(FVector2D(XPos,YPos))),&Brushes[B],ESlateDrawEffect::None,Style.GetColorAndOpacityTint());};
  Box(0,110,207,122,40);Box(1,106,297+57*Selected,490,49);
  const float Width[]={98,70,110,156};
  for(int32 R=0;R<4;++R)Box(2+R,127,308+57*R,Width[R],32);
  Box(6,104,820,400,52);return L+2;
 }
private:TArray<FSlateBrush> Brushes;
};

class SGlistPauseMenu final : public SCompoundWidget
{
public:
 SLATE_BEGIN_ARGS(SGlistPauseMenu){} SLATE_END_ARGS()
 void Construct(const FArguments&,AGlistCharacter* User,const TArray<FSlateBrush>& Brushes,UTexture2D* Texture,const TArray<TObjectPtr<UMaterialInstanceDynamic>>& Materials,TSharedRef<SWidget> Settings)
 {
  Owner=User;MIDs=Materials;SetRenderOpacity(0);
  ButtonStyle=FButtonStyle().SetNormal(FSlateNoResource()).SetHovered(FSlateNoResource()).SetPressed(FSlateNoResource());
  auto Canvas=SNew(SConstraintCanvas);
  for(int32 R=0;R<4;++R)Canvas->AddSlot().Anchors(FAnchors(0,0)).Alignment(FVector2D::ZeroVector).Offset(FMargin(106,297+57*R,490,49))
   [SNew(SButton).ButtonStyle(&ButtonStyle).IsFocusable(false).ContentPadding(0)
    .OnHovered_Lambda([this,R]{Select(R);}).OnClicked_Lambda([this,R]{Select(R);Activate();return FReply::Handled();})];
  PauseView=SNew(SOverlay)+SOverlay::Slot()[SAssignNew(Artwork,SPauseArtwork,Brushes)]+SOverlay::Slot()[Canvas];
  SettingsView=Settings;SettingsView->SetVisibility(EVisibility::Collapsed);
  ChildSlot[SNew(SOverlay)
   +SOverlay::Slot()[SAssignNew(Blur,SBackgroundBlur).BlurStrength(0)]
   +SOverlay::Slot()[SAssignNew(Dim,SImage).Image(FCoreStyle::Get().GetBrush("WhiteBrush")).ColorAndOpacity(FLinearColor(0,0,0,.15f)).Visibility(EVisibility::HitTestInvisible)]
   +SOverlay::Slot()[SNew(SPauseBackdrop,Texture)]
   +SOverlay::Slot()[SNew(SScaleBox).Stretch(EStretch::ScaleToFit)
    [SNew(SBox).WidthOverride(1672).HeightOverride(941)[SNew(SOverlay)
     +SOverlay::Slot()[PauseView.ToSharedRef()]
     +SOverlay::Slot()[SettingsView.ToSharedRef()]]]]];
  Select(0);
 }
 void Back(){if(bSettings)ShowSettings(false);else bClosing=true;}
 virtual bool SupportsKeyboardFocus() const override{return true;}
 virtual FReply OnKeyDown(const FGeometry&,const FKeyEvent& E) override
 {
  if(bClosing)return FReply::Handled();
  if(E.GetKey()==EKeys::Escape&&!E.IsRepeat())Back();
  else if(E.GetKey()==EKeys::Up||E.GetKey()==EKeys::W)Select((Selected+3)%4);
  else if(E.GetKey()==EKeys::Down||E.GetKey()==EKeys::S)Select((Selected+1)%4);
  else if(E.GetKey()==EKeys::Enter&&!E.IsRepeat())Activate();
  return FReply::Handled();
 }
 virtual void Tick(const FGeometry& G,double Time,float Dt) override
 {
  SCompoundWidget::Tick(G,Time,Dt);
  Fade=FMath::Clamp(Fade+(bClosing?-1.f/.18f:1.f/.24f)*FMath::Min(Dt,.05f),0.f,1.f);
  const float Ease=Fade*Fade*(3-2*Fade);SetRenderOpacity(Ease);Blur->SetBlurStrength(2.2f*Ease);
  DimAlpha=FMath::FInterpTo(DimAlpha,bSettings?.4f:.15f,FMath::Min(Dt,.05f),12.f);
  Dim->SetColorAndOpacity(FLinearColor(0,0,0,DimAlpha));
  ScreenFade=FMath::Min(1.f,ScreenFade+FMath::Min(Dt,.05f)/.18f);
  (bSettings?SettingsView:PauseView)->SetRenderOpacity(ScreenFade*ScreenFade*(3-2*ScreenFade));
  if(bClosing&&Fade<=0&&Owner.IsValid())Owner->ClosePauseMenu();
 }
private:
 void Activate(){if(Selected==0)bClosing=true;else if(Selected==2)ShowSettings(true);}
 void ShowSettings(bool Show)
 {
  bSettings=Show;ScreenFade=0;
  PauseView->SetVisibility(Show?EVisibility::Collapsed:EVisibility::Visible);
  SettingsView->SetVisibility(Show?EVisibility::Visible:EVisibility::Collapsed);
  auto View=Show?SettingsView:PauseView;View->SetRenderOpacity(0);
  FSlateApplication::Get().SetKeyboardFocus(Show?SettingsView.ToSharedRef():AsShared(),EFocusCause::SetDirectly);
 }
 void Select(int32 Row)
 {
  if(bClosing)return;Selected=Row;Artwork->Selected=Row;Artwork->Invalidate(EInvalidateWidgetReason::Paint);
  for(int32 R=0;R<4;++R)MIDs[2+R]->SetVectorParameterValue(TEXT("Ink"),R==Row?FLinearColor(.004f,.004f,.003f,1):FLinearColor(.48f,.46f,.41f,1));
 }
 TWeakObjectPtr<AGlistCharacter> Owner;TArray<TObjectPtr<UMaterialInstanceDynamic>> MIDs;
 TSharedPtr<SPauseArtwork> Artwork;TSharedPtr<SBackgroundBlur> Blur;FButtonStyle ButtonStyle;
 TSharedPtr<SWidget> PauseView,SettingsView;
 TSharedPtr<SImage> Dim;
 int32 Selected=0;float Fade=0,ScreenFade=1,DimAlpha=.15f;bool bClosing=false,bSettings=false;
};
}

void AGlistCharacter::TogglePauseMenu()
{
 if(PauseMenuWidget.IsValid()){StaticCastSharedPtr<SGlistPauseMenu>(PauseMenuWidget)->Back();return;}
 auto* PC=Cast<APlayerController>(Controller);
 if(!PC||!PC->IsLocalController()||!PC->GetLocalPlayer()||!PauseArtworkMaterial||!PauseArtworkTexture)return;
 auto* Viewport=GetWorld()->GetGameViewport();if(!Viewport)return;
 CloseGateKeypad();PauseArtworkMIDs.Reset();TArray<FSlateBrush> Brushes;
 auto Add=[&](float X,float Y,float W,float H,float Mode)
 {
  auto* MID=UMaterialInstanceDynamic::Create(PauseArtworkMaterial,this);PauseArtworkMIDs.Add(MID);
  MID->SetVectorParameterValue(TEXT("Rect"),FLinearColor(X/1672,Y/941,W/1672,H/941));
  MID->SetScalarParameterValue(TEXT("Mode"),Mode);MID->SetVectorParameterValue(TEXT("Ink"),FLinearColor(.48f,.46f,.41f,1));
  FSlateBrush Brush;Brush.SetResourceObject(MID);Brush.DrawAs=ESlateBrushDrawType::Image;Brush.ImageSize=FVector2D(W,H);Brushes.Add(Brush);
 };
 Add(110,207,122,40,0);Add(106,297,490,49,2);
 Add(127,308,98,32,1);Add(127,365,70,32,0);Add(127,422,110,32,0);Add(127,479,156,32,0);Add(104,820,400,52,3);
 auto Settings=MakeGlistSettingsPanel(this,SettingsArtworkTexture,PauseArtworkMaterial,Brushes[1],PauseArtworkMIDs,
  FSimpleDelegate::CreateWeakLambda(this,[this]{TogglePauseMenu();}));
 PauseMenuWidget=SNew(SGlistPauseMenu,this,Brushes,PauseArtworkTexture.Get(),PauseArtworkMIDs,Settings);
 Viewport->AddViewportWidgetForPlayer(PC->GetLocalPlayer(),PauseMenuWidget.ToSharedRef(),200);
 if (PauseMenuMusic)
    {
        if (IsValid(PauseMenuAudioComponent))
        {
            PauseMenuAudioComponent->Stop();
            PauseMenuAudioComponent = nullptr;
        }

        PauseMenuAudioComponent = UGameplayStatics::CreateSound2D(
            this,
            PauseMenuMusic,
            PauseMenuMusicVolume,
            1.0f,
            0.0f,
            nullptr,
            false,
            true
        );

        if (PauseMenuAudioComponent)
        {
            PauseMenuAudioComponent->SoundClassOverride=UGlistGameplaySettings::Get()->GetMusicSoundClass();
            PauseMenuMusic->VirtualizationMode=EVirtualizationMode::PlayWhenSilent;
            PauseMenuAudioComponent->bIsUISound = true;
            PauseMenuAudioComponent->FadeIn(PauseMenuMusicFadeIn);
        }
    }
 RequestSprint(false);PC->SetIgnoreMoveInput(true);PC->SetIgnoreLookInput(true);PC->bShowMouseCursor=true;
 FInputModeUIOnly Mode;Mode.SetWidgetToFocus(PauseMenuWidget);Mode.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);PC->SetInputMode(Mode);
 UE_LOG(LogTemp,Display,TEXT("GLIST_PAUSE_OPEN world_paused=%d"),GetWorld()->IsPaused());
}
void AGlistCharacter::ClosePauseMenu()
{
    if(!PauseMenuWidget.IsValid())return;

    if (IsValid(PauseMenuAudioComponent))
    {
        PauseMenuAudioComponent->FadeOut(
            PauseMenuMusicFadeOut,
            0.0f
        );
    }

    if(auto* PC=Cast<APlayerController>(Controller))
    {
        if(PC->GetLocalPlayer()&&GetWorld()->GetGameViewport())
            GetWorld()->GetGameViewport()->RemoveViewportWidgetForPlayer(
                PC->GetLocalPlayer(),
                PauseMenuWidget.ToSharedRef()
            );

        PC->SetIgnoreMoveInput(false);
        PC->SetIgnoreLookInput(false);
        PC->bShowMouseCursor=false;
        PC->SetInputMode(FInputModeGameOnly());
    }

    PauseMenuWidget.Reset();
    PauseArtworkMIDs.Reset();
    UE_LOG(LogTemp,Display,TEXT("GLIST_PAUSE_CLOSED"));
}
