#include "SGlistKeypadArtwork.h"
#include "Engine/Texture2D.h"
#include "Engine/StaticMeshActor.h"
#include "Brushes/SlateNoResource.h"
#include "Widgets/Layout/SConstraintCanvas.h"
#include "GlistCharacter.h"
#include "GlistCodeGate.h"
#include "GlistPullUpBar.h"
#include "GlistBenchPress.h"
#include "GlistMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Engine/GameViewportClient.h"
#include "Engine/LocalPlayer.h"
#include "EngineUtils.h"
#include "InputCoreTypes.h"
#include "TimerManager.h"
#include "Kismet/GameplayStatics.h"
#include "Components/StaticMeshComponent.h"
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
  {
   Canvas->AddSlot().Alignment(FVector2D::ZeroVector).Offset(FMargin(147+I*55,116,40,42))[SNew(SBox).HAlign(HAlign_Center).VAlign(VAlign_Center)
    [SAssignNew(Digits[I],STextBlock).Text_Lambda([this,I]{return I<Entry.Len()?FText::FromString(FString::Chr(Entry[I])):FText::GetEmpty();}).Font(FCoreStyle::GetDefaultFontStyle("Bold",29)).ColorAndOpacity_Lambda([this,I]{return bSuccess?FLinearColor(.45f,.85f,.55f,1):ErrorTime>0&&I==3?FLinearColor(1,.22f,.12f,1):Amber;})]];
   // Light travels through empty slots; the next digit breathes more prominently.
   Canvas->AddSlot().Alignment(FVector2D::ZeroVector).Offset(FMargin(151+I*55,159,32,3))
    [SNew(SBorder).BorderImage(&DashBrush).BorderBackgroundColor_Lambda([this,I]
    {
     if(bSuccess)return FLinearColor(.35f,.85f,.5f,.9f);
     if(ErrorTime>0)return FLinearColor(1,.18f,.08f,I==3?.95f:.35f);
     const float Pulse=.5f+.5f*FMath::Sin(IdleTime*3.4f-I*.65f);
     return FLinearColor(1,.68f,.18f,I<Entry.Len()?.25f:(I==Entry.Len()?.3f+.7f*Pulse:.1f+.25f*Pulse));
    })];
  }
  for(int32 Row=0;Row<4;++Row)
   for(int32 Col=0;Col<3;++Col)
   {
    int32 Value=Row<3?Row*3+Col+1:(Col==0?-1:Col==1?0:10);
    Canvas->AddSlot().Alignment(FVector2D::ZeroVector).Offset(FMargin(94+Col*107,190+Row*57,97,49))[SNew(SButton).IsFocusable(false)
     .IsEnabled_Lambda([this]{return !bPending&&!bSuccess&&!bClosing&&ErrorTime<=0;}).ButtonStyle(&KeyStyle)
     .OnClicked_Lambda([this,Value]{Press(Value);return FReply::Handled();})];
   }
  Canvas->AddSlot().Alignment(FVector2D::ZeroVector).Offset(FMargin(55,417,390,20))[SNew(SBox).HAlign(HAlign_Center)
   [SNew(STextBlock).Text_Lambda([this]{return FText::FromString(Status);}).Font(FCoreStyle::GetDefaultFontStyle("Regular",12)).ColorAndOpacity_Lambda([this]{return bSuccess?FLinearColor(.3f,.85f,.4f,1):FLinearColor(.95f,.45f,.25f,1);})]];
  ChildSlot[SNew(SOverlay)
   +SOverlay::Slot()[SAssignNew(BackgroundBlur,SBackgroundBlur).BlurStrength(0.f)]
   +SOverlay::Slot()[SNew(SBorder).BorderImage(&DimBrush)]
   +SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Center)[SAssignNew(Panel,SBox).WidthOverride(500).HeightOverride(454)[Canvas]]];
  Panel->SetRenderTransform(FSlateRenderTransform(FVector2D(0,8)));
  Panel->SetRenderTransformPivot(FVector2D(.5f,.5f));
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
  const float Step=FMath::Min(Dt,.05f);IdleTime+=Step;
  if(!Gate.IsValid()||!Gate->CanUse(Owner.Get(),false))bClosing=true;
  if(bSuccess&&(SuccessTime+=Step)>.32f)bClosing=true;
  if(ErrorTime>0)
  {
   ErrorTime=FMath::Max(0.f,ErrorTime-Step);
   if(ErrorTime==0)Entry.Empty();
  }
  if(AutoSubmit>0&&!bClosing)
  {
   AutoSubmit-=Step;
   if(AutoSubmit<=0)Press(10);
  }
  const float Shake=ErrorTime>0?FMath::Sin((.65f-ErrorTime)*65.f)*7.f*(ErrorTime/.65f):0.f;
  Digits[3]->SetRenderTransform(FSlateRenderTransform(FVector2D(Shake,0)));
  if(bPending&&(PendingTime+=Dt)>5.f){bPending=false;Status=TEXT("Нет ответа. Попробуйте ещё раз");}
  Fade=FMath::Clamp(Fade+(bClosing?-Step/.28f:Step/.32f),0.f,1.f);
  const float Ease=Fade*Fade*(3.f-2.f*Fade);
  SetRenderOpacity(Ease);BackgroundBlur->SetBlurStrength(2.5f*Ease);
  Panel->SetRenderTransform(FSlateRenderTransform(.96f+.04f*Ease,FVector2D(0,(bSuccess?-12:10)*(1-Ease))));
  if(bClosing&&Fade<=0)Owner->CloseGateKeypad();
 }
 void Result(bool Success)
 {
  if(Success&&!bSuccess&&Owner.IsValid()&&Gate.IsValid()&&Gate->SuccessSound)
   UGameplayStatics::PlaySound2D(Owner.Get(),Gate->SuccessSound,.55f);
  bPending=false;bSuccess=Success;AutoSubmit=0;
  Status=Success?TEXT("Доступ разрешён"):TEXT("Неверный код — попробуйте ещё раз");
  if(!Success)ErrorTime=.65f;
 }
private:
 void Press(int32 Value)
 {
  if(bPending||bSuccess||bClosing||ErrorTime>0)return;
  if(Value==-1){Entry=Entry.LeftChop(1);AutoSubmit=0;Status.Empty();return;}
  if(Value>=0&&Value<10)
  {
   if(Entry.Len()<4)
   {
    Entry+=FString::FromInt(Value);
    if(Gate.IsValid()&&Gate->KeypressSound)UGameplayStatics::PlaySound2D(Owner.Get(),Gate->KeypressSound,.65f,1.f+(Value%3-1)*.025f);
    if(Entry.Len()==4)AutoSubmit=.14f;
   }
   Status.Empty();return;
  }
  AutoSubmit=0;
  if(Entry.Len()!=4){Status=TEXT("Введите все четыре цифры");return;}
  if(Owner.IsValid()&&Gate.IsValid()){bPending=true;PendingTime=0;Status=TEXT("Проверка…");Owner->SubmitGateCode(Gate.Get(),Entry);}
 }
 TWeakObjectPtr<AGlistCharacter> Owner;TWeakObjectPtr<AGlistCodeGate> Gate;
 TSharedPtr<SBox> Panel;FString Entry,Status;
 TSharedPtr<STextBlock> Digits[4];
 TSharedPtr<SBackgroundBlur> BackgroundBlur;
 FButtonStyle KeyStyle;FSlateBrush ArtworkBrush;
 bool bPending=false,bSuccess=false,bClosing=false;float Fade=0,SuccessTime=0,PendingTime=0,IdleTime=0,ErrorTime=0,AutoSubmit=0;
 FSlateRoundedBoxBrush DashBrush{FLinearColor::White,1.5f};
 const FLinearColor Amber{.95f,.56f,.06f,1};
 FSlateRoundedBoxBrush DimBrush{FLinearColor(0,0,0,.18f),0.f};
};
}
void AGlistCharacter::OpenGateKeypad(AGlistCodeGate* Gate)
{
 auto* PC=Cast<APlayerController>(Controller);
 if(IsPauseMenuOpen()||GateKeypadWidget.IsValid()||!PC||!PC->IsLocalController()||!PC->GetLocalPlayer()||!Gate||!Gate->CanUse(this,true))return;
 auto* Viewport=GetWorld()->GetGameViewport();if(!Viewport)return;
 if (Gate->Keypad) PlayInteractionGesture(Gate->Keypad->GetActorLocation());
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
 if (Success && Gate->Keypad) MulticastInteractionGesture(Gate->Keypad->GetActorLocation());
}
void AGlistCharacter::ClientGateCodeResult_Implementation(AGlistCodeGate* Gate,bool Success)
{
 if(GateKeypadWidget.IsValid()&&ActiveCodeGate==Gate)
 {
  StaticCastSharedPtr<SGlistGateKeypad>(GateKeypadWidget)->Result(Success);
  // The widget owns its exit animation, including on a slow rendering frame.
 }
}
void AGlistCharacter::EndPlay(const EEndPlayReason::Type Reason){ClosePauseMenu();CloseGateKeypad();Super::EndPlay(Reason);}

class SGlistInteractionHint : public SCompoundWidget
{
public:
 SLATE_BEGIN_ARGS(SGlistInteractionHint){} SLATE_END_ARGS()
 void Construct(const FArguments&,APlayerController* PC)
 {
  WeakPC=PC;SetCanTick(true);SetVisibility(EVisibility::HitTestInvisible);
  ChildSlot[SNew(SConstraintCanvas)
   +SConstraintCanvas::Slot().Alignment(FVector2D(.5f,1.f)).Offset_Lambda([this]{return FMargin(Position.X,Position.Y+5*(1-Alpha),210,42);})
   [SAssignNew(Hint,SBorder).BorderImage(&Brush).Padding(12,8)
    [SAssignNew(Label,STextBlock).Justification(ETextJustify::Center).Font(FCoreStyle::GetDefaultFontStyle("Bold",14)).ColorAndOpacity(FLinearColor(.95f,.73f,.3f,1))]]];
  Hint->SetRenderOpacity(0);
  Hint->SetVisibility(EVisibility::Hidden);
 }
 virtual void Tick(const FGeometry& G,double Time,float Dt) override
 {
  SCompoundWidget::Tick(G,Time,Dt);
  auto* PC=WeakPC.Get();auto* User=PC?Cast<AGlistCharacter>(PC->GetPawn()):nullptr;
  FVector Anchor = FVector::ZeroVector;
  const TCHAR* Prompt = nullptr;
  const bool bCentered = User && User->IsSleeping() && !User->IsPauseMenuOpen();
  if (bCentered) Prompt = TEXT("E  —  Встать");
  if(User&&!User->IsGateKeypadOpen()&&!User->IsPauseMenuOpen()&&!User->GetPullUpBar())
  {
   BedRefresh -= Dt;
   if (BedRefresh <= 0.f)
   {
    NearbyBed = User->FindSleepingBed();
    BedRefresh = .15f;
   }
   if (!Prompt)
   for(TActorIterator<AGlistCodeGate> It(User->GetWorld());It;++It)
   {
    if(It->IsOpen()||!It->CanUse(User,true))continue;
    FVector Center,Extent;It->Keypad->GetActorBounds(false,Center,Extent);
    Anchor=Center+FVector(0,0,Extent.Z+12);
    Prompt=TEXT("E  —  Ввести код");
    break;
   }
   if (!Prompt)
    if (const auto* Bar = User->FindPullUpBar())
    {
     Anchor = Bar->GetUseLocation() + FVector(0, 0, 62);
     Prompt = Bar->IsA<AGlistBenchPress>() ? TEXT("E  —  Жим лёжа") : TEXT("E  —  Турник");
    }
   if (!Prompt && NearbyBed.IsValid())
   {
    Anchor = NearbyBed->GetActorLocation() + FVector(0, 0, 50);
    Prompt = TEXT("E  —  Лечь");
   }
  }
  bool Show=false;
  FVector2D Screen;
  if(Prompt&&(bCentered||PC->ProjectWorldLocationToScreen(Anchor,Screen,true)))
  {
   int32 X,Y;PC->GetViewportSize(X,Y);
   if(X>0&&Y>0)
   {
    const FVector2D Size=G.GetLocalSize();
    Position=bCentered ? FVector2D(Size.X*.5, Size.Y*.88)
     : FVector2D(FMath::Clamp(Screen.X*Size.X/X,110.,FMath::Max(110.,Size.X-110)),FMath::Clamp(Screen.Y*Size.Y/Y,50.,FMath::Max(50.,Size.Y-15)));
    if (LastPrompt != Prompt)
    {
     LastPrompt = Prompt;
     Label->SetText(FText::FromString(Prompt));
    }
    Show=true;
   }
  }
  const float Step=FMath::Min(Dt,.05f);
  Alpha=FMath::Clamp(Alpha+(Show?Step/.28f:-Step/.22f),0.f,1.f);
  const float Ease=Alpha*Alpha*(3-2*Alpha);
  // Rounded-box outlines have their own tint; fade it too, then stop painting
  // the complete hint once the transition ends (the parent keeps ticking).
  Brush.OutlineSettings.Color=FLinearColor(.5f,.36f,.1f,Ease);
  Hint->SetRenderOpacity(Ease);
  Hint->SetVisibility(Alpha>0?EVisibility::HitTestInvisible:EVisibility::Hidden);
 }
private:
 TWeakObjectPtr<APlayerController> WeakPC;TSharedPtr<SBorder> Hint;FVector2D Position=FVector2D::ZeroVector;float Alpha=0;
 TSharedPtr<STextBlock> Label;
 FString LastPrompt;
 TWeakObjectPtr<AStaticMeshActor> NearbyBed;
 float BedRefresh=0.f;
 FSlateRoundedBoxBrush Brush{FLinearColor(.02f,.02f,.015f,.88f),6.f,FLinearColor(.5f,.36f,.1f,1),1.f};
};
TSharedRef<SWidget> MakeGlistInteractionHint(APlayerController* Controller)
{
 return SNew(SGlistInteractionHint,Controller);
}
