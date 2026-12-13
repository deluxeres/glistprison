#include "SGlistKeypadArtwork.h"
#include "Engine/Texture2D.h"
#include "Brushes/SlateNoResource.h"
#include "Widgets/Layout/SConstraintCanvas.h"
#include "GlistCharacter.h"
#include "GlistCodeGate.h"
#include "GlistMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Engine/GameViewportClient.h"
#include "Engine/LocalPlayer.h"
#include "EngineUtils.h"
#include "InputCoreTypes.h"
#include "TimerManager.h"
#include "Brushes/SlateRoundedBoxBrush.h"
#include "Styling/CoreStyle.h"
#include "Widgets/SCompoundWidget.h"
#include "Widgets/SOverlay.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/Layout/SBackgroundBlur.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Text/STextBlock.h"

namespace
{
class SGlistGateKeypad : public SCompoundWidget
{
public:
 SLATE_BEGIN_ARGS(SGlistGateKeypad){} SLATE_END_ARGS()
 void Construct(const FArguments&,AGlistCharacter* InOwner,AGlistCodeGate* InGate)
 {
  Owner=InOwner;Gate=InGate;SetCanTick(true);SetRenderOpacity(0.f);
  ArtworkBrush.SetResourceObject(InGate->KeypadArtwork);ArtworkBrush.ImageSize=FVector2D(575,501);ArtworkBrush.DrawAs=ESlateBrushDrawType::Image;
  KeyStyle.SetNormal(FSlateNoResource());
  KeyStyle.SetHovered(FSlateRoundedBoxBrush(FLinearColor(.85f,.5f,.1f,.12f),8.f,FLinearColor(1,.7f,.25f,.65f),1.f));
  KeyStyle.SetPressed(FSlateRoundedBoxBrush(FLinearColor(.9f,.55f,.08f,.28f),8.f));
  KeyStyle.SetDisabled(FSlateNoResource());KeyStyle.SetNormalPadding(FMargin(0));KeyStyle.SetPressedPadding(FMargin(0));
  TSharedRef<SConstraintCanvas> Canvas=SNew(SConstraintCanvas);
  Canvas->AddSlot().Alignment(FVector2D::ZeroVector).Offset(FMargin(0,0,500,454))[SNew(SGlistKeypadArtwork,&ArtworkBrush)];
  Canvas->AddSlot().Alignment(FVector2D::ZeroVector).Offset(FMargin(441,0,53,49))[SNew(SButton).ButtonStyle(&KeyStyle).IsFocusable(false).OnClicked_Lambda([this]{bClosing=true;return FReply::Handled();})];
  for(int32 I=0;I<4;++I)
   Canvas->AddSlot().Alignment(FVector2D::ZeroVector).Offset(FMargin(147+I*55,116,40,42))[SNew(SBox).HAlign(HAlign_Center).VAlign(VAlign_Center)
    [SNew(STextBlock).Text_Lambda([this,I]{return I<Entry.Len()?FText::FromString(FString::Chr(Entry[I])):FText::GetEmpty();}).Font(FCoreStyle::GetDefaultFontStyle("Bold",29)).ColorAndOpacity(Amber)]];
  for(int32 Row=0;Row<4;++Row)
   for(int32 Col=0;Col<3;++Col)
   {
    int32 Value=Row<3?Row*3+Col+1:(Col==0?-1:Col==1?0:10);
    Canvas->AddSlot().Alignment(FVector2D::ZeroVector).Offset(FMargin(94+Col*107,190+Row*57,97,49))[SNew(SButton).IsFocusable(false)
     .IsEnabled_Lambda([this]{return !bPending&&!bSuccess&&!bClosing;}).ButtonStyle(&KeyStyle)
     .OnClicked_Lambda([this,Value]{Press(Value);return FReply::Handled();})];
   }
  Canvas->AddSlot().Alignment(FVector2D::ZeroVector).Offset(FMargin(55,417,390,20))[SNew(SBox).HAlign(HAlign_Center)
   [SNew(STextBlock).Text_Lambda([this]{return FText::FromString(Status);}).Font(FCoreStyle::GetDefaultFontStyle("Regular",12)).ColorAndOpacity_Lambda([this]{return bSuccess?FLinearColor(.3f,.85f,.4f,1):FLinearColor(.95f,.45f,.25f,1);})]];
  ChildSlot[SNew(SOverlay)
   +SOverlay::Slot()[SAssignNew(BackgroundBlur,SBackgroundBlur).BlurStrength(0.f)]
   +SOverlay::Slot()[SNew(SBorder).BorderImage(&DimBrush)]
   +SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Center)[SAssignNew(Panel,SBox).WidthOverride(500).HeightOverride(454)[Canvas]]];
  Panel->SetRenderTransform(FSlateRenderTransform(FVector2D(0,8)));
 }

 virtual bool SupportsKeyboardFocus() const override{return true;}
 virtual FReply OnKeyDown(const FGeometry&,const FKeyEvent& E) override
 {
  const FKey K=E.GetKey();if(K==EKeys::Escape){bClosing=true;return FReply::Handled();}
  if(K==EKeys::Enter){Press(10);return FReply::Handled();}
  if(K==EKeys::BackSpace||K==EKeys::Delete){Press(-1);return FReply::Handled();}
  const FKey Main[]={EKeys::Zero,EKeys::One,EKeys::Two,EKeys::Three,EKeys::Four,EKeys::Five,EKeys::Six,EKeys::Seven,EKeys::Eight,EKeys::Nine};
  const FKey Num[]={EKeys::NumPadZero,EKeys::NumPadOne,EKeys::NumPadTwo,EKeys::NumPadThree,EKeys::NumPadFour,EKeys::NumPadFive,EKeys::NumPadSix,EKeys::NumPadSeven,EKeys::NumPadEight,EKeys::NumPadNine};
  for(int32 I=0;I<10;++I)if(K==Main[I]||K==Num[I]){Press(I);return FReply::Handled();}
  return FReply::Handled();
 }
 virtual void Tick(const FGeometry& G,double Time,float Dt) override
 {
  SCompoundWidget::Tick(G,Time,Dt);
  if(!Owner.IsValid())return;
  if(!Gate.IsValid()||!Gate->CanUse(Owner.Get(),false))bClosing=true;
  if(bSuccess&&(SuccessTime+=Dt)>.65f)bClosing=true;
  if(bPending&&(PendingTime+=Dt)>5.f){bPending=false;Status=TEXT("Нет ответа. Попробуйте ещё раз");}
  const float Step=FMath::Min(Dt,.05f);
  Fade=FMath::Clamp(Fade+(bClosing?-Step/.18f:Step/.24f),0.f,1.f);
  const float Ease=Fade*Fade*(3.f-2.f*Fade);
  SetRenderOpacity(Ease);BackgroundBlur->SetBlurStrength(2.5f*Ease);
  Panel->SetRenderTransform(FSlateRenderTransform(FVector2D(0,8*(1-Ease))));
  if(bClosing&&Fade<=0)Owner->CloseGateKeypad();
 }
 void Result(bool Success){bPending=false;bSuccess=Success;Status=Success?TEXT("Доступ разрешён"):TEXT("Неверный код или доступ недоступен");if(!Success)Entry.Empty();}
private:
 void Press(int32 Value)
 {
  if(bPending||bSuccess||bClosing)return;
  if(Value==-1){Entry=Entry.LeftChop(1);Status.Empty();return;}
  if(Value<10){if(Entry.Len()<4)Entry+=FString::FromInt(Value);Status.Empty();return;}
  if(Entry.Len()!=4){Status=TEXT("Введите все четыре цифры");return;}
  if(Owner.IsValid()&&Gate.IsValid()){bPending=true;PendingTime=0;Status=TEXT("Проверка…");Owner->SubmitGateCode(Gate.Get(),Entry);}
 }
 TWeakObjectPtr<AGlistCharacter> Owner;TWeakObjectPtr<AGlistCodeGate> Gate;
 TSharedPtr<SBox> Panel;FString Entry,Status;
 TSharedPtr<SBackgroundBlur> BackgroundBlur;
 FButtonStyle KeyStyle;FSlateBrush ArtworkBrush;
 bool bPending=false,bSuccess=false,bClosing=false;float Fade=0,SuccessTime=0,PendingTime=0;
 const FLinearColor Amber{.95f,.56f,.06f,1};
 FSlateRoundedBoxBrush DimBrush{FLinearColor(0,0,0,.18f),0.f};
};
}
void AGlistCharacter::OpenGateKeypad(AGlistCodeGate* Gate)
{
 auto* PC=Cast<APlayerController>(Controller);
 if(GateKeypadWidget.IsValid()||!PC||!PC->IsLocalController()||!PC->GetLocalPlayer()||!Gate||!Gate->CanUse(this,true))return;
 auto* Viewport=GetWorld()->GetGameViewport();if(!Viewport)return;
 ActiveCodeGate=Gate;GateKeypadWidget=SNew(SGlistGateKeypad,this,Gate);
 Viewport->AddViewportWidgetForPlayer(PC->GetLocalPlayer(),GateKeypadWidget.ToSharedRef(),100);
 RequestSprint(false);PC->SetIgnoreMoveInput(true);PC->SetIgnoreLookInput(true);PC->bShowMouseCursor=true;
 FInputModeUIOnly Mode;Mode.SetWidgetToFocus(GateKeypadWidget);Mode.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);PC->SetInputMode(Mode);
}
void AGlistCharacter::CloseGateKeypad()
{
 GetWorldTimerManager().ClearTimer(GateUICloseTimer);
 if(!GateKeypadWidget.IsValid())return;
 if(auto* PC=Cast<APlayerController>(Controller))
 {
  if(PC->GetLocalPlayer()&&GetWorld()->GetGameViewport())GetWorld()->GetGameViewport()->RemoveViewportWidgetForPlayer(PC->GetLocalPlayer(),GateKeypadWidget.ToSharedRef());
  PC->SetIgnoreMoveInput(false);PC->SetIgnoreLookInput(false);PC->bShowMouseCursor=false;PC->SetInputMode(FInputModeGameOnly());
 }
 GateKeypadWidget.Reset();ActiveCodeGate.Reset();
}
void AGlistCharacter::SubmitGateCode(AGlistCodeGate* Gate,const FString& Code){ServerSubmitGateCode(Gate,Code);}
void AGlistCharacter::ServerSubmitGateCode_Implementation(AGlistCodeGate* Gate,const FString& Code)
{
 const bool Success=IsValid(Gate)&&Gate->GetWorld()==GetWorld()&&Gate->Submit(this,Code);ClientGateCodeResult(Gate,Success);
}
void AGlistCharacter::ClientGateCodeResult_Implementation(AGlistCodeGate* Gate,bool Success)
{
 if(GateKeypadWidget.IsValid()&&ActiveCodeGate==Gate)
 {
  StaticCastSharedPtr<SGlistGateKeypad>(GateKeypadWidget)->Result(Success);
  if(Success)GetWorldTimerManager().SetTimer(GateUICloseTimer,this,&AGlistCharacter::CloseGateKeypad,.95f,false);
 }
}
void AGlistCharacter::EndPlay(const EEndPlayReason::Type Reason){CloseGateKeypad();Super::EndPlay(Reason);}

TSharedRef<SWidget> MakeGlistGateHint(APlayerController* Controller)
{
 static const FSlateRoundedBoxBrush Brush(FLinearColor(.02f,.02f,.015f,.88f),6.f,FLinearColor(.5f,.36f,.1f,1),1.f);
 TWeakObjectPtr<APlayerController> WeakPC=Controller;
 return SNew(SOverlay).Visibility(EVisibility::HitTestInvisible)
 +SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Bottom).Padding(0,0,0,70)
 [SNew(SBorder).BorderImage(&Brush).Padding(14,8).Visibility_Lambda([WeakPC]
 {
  auto* PC=WeakPC.Get();auto* User=PC?Cast<AGlistCharacter>(PC->GetPawn()):nullptr;
  if(User&&!User->IsGateKeypadOpen())for(TActorIterator<AGlistCodeGate> It(User->GetWorld());It;++It)if(It->CanUse(User,true))return EVisibility::HitTestInvisible;
  return EVisibility::Collapsed;
 })[SNew(STextBlock).Text(FText::FromString(TEXT("E  —  Ввести код"))).Font(FCoreStyle::GetDefaultFontStyle("Bold",14)).ColorAndOpacity(FLinearColor(.95f,.73f,.3f,1))]];
}
