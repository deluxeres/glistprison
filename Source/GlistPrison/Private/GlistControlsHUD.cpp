#include "GlistControlsHUD.h"
#include "GlistCharacter.h"
#include "GlistGameplaySettings.h"
#include "Engine/Canvas.h"
#include "Engine/GameViewportClient.h"
#include "Engine/LocalPlayer.h"
#include "GameFramework/PlayerController.h"
#include "InputCoreTypes.h"
#include "Brushes/SlateRoundedBoxBrush.h"
#include "Rendering/DrawElements.h"
#include "Styling/CoreStyle.h"
#include "Widgets/SCompoundWidget.h"
#include "Widgets/SLeafWidget.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Layout/SBackgroundBlur.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SSpacer.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/Text/STextBlock.h"
TSharedRef<SWidget> MakeGlistInteractionHint(APlayerController* Controller);
TSharedRef<SWidget> MakeGlistPullUpPrompt(APlayerController* Controller);

namespace
{
const FLinearColor Ink(.88f,.88f,.85f,1.f);
const FLinearColor Muted(.43f,.43f,.41f,1.f);

class SStaminaMeter : public SLeafWidget
{
public:
    SLATE_BEGIN_ARGS(SStaminaMeter) {} SLATE_ARGUMENT(APlayerController*,Player) SLATE_END_ARGS()
    void Construct(const FArguments& Args){Player=Args._Player;SetVisibility(EVisibility::HitTestInvisible);}
    virtual FVector2D ComputeDesiredSize(float) const override{return FVector2D(390,24);}
    virtual void Tick(const FGeometry& G,double Time,float Dt) override
    {
        SLeafWidget::Tick(G,Time,Dt);Clock=Time;
        const auto* C=Player.IsValid()?Cast<AGlistCharacter>(Player->GetPawn()):nullptr;
        Display=FMath::FInterpTo(Display,C?C->GetStaminaRatio():1.f,Dt,9.f);
    }
    virtual int32 OnPaint(const FPaintArgs&,const FGeometry& G,const FSlateRect&,FSlateWindowElementList& Draw,int32 Layer,const FWidgetStyle& Style,bool) const override
    {
        const FVector2D Size=G.GetLocalSize();const float Width=Size.X*Display;
        static const FSlateRoundedBoxBrush Back(FLinearColor::White,2.f);
        FSlateDrawElement::MakeBox(Draw,Layer,G.ToPaintGeometry(),&Back,ESlateDrawEffect::None,FLinearColor(.025f,.021f,.012f,.28f)*Style.GetColorAndOpacityTint());
        if(Width>.5f)
        {
            TArray<FSlateGradientStop> Stops;
            for(int32 I=0;I<=12;++I)
            {
                const float X=I/12.f;
                FLinearColor Color=FMath::Lerp(FLinearColor(1.f,.94f,.70f,.98f),FLinearColor(.07f,.055f,.025f,.06f),X*X*(3-2*X));
                const float Shine=.075f*FMath::Exp(-FMath::Square((X-FMath::Frac(float(Clock)*.13f))/.18f));
                Color.R+=Shine;Color.G+=Shine;Color.B+=Shine*.7f;
                Stops.Emplace(FVector2D(X*Width,0),Color*Style.GetColorAndOpacityTint());
            }
            const auto Geometry=G.ToPaintGeometry(FVector2D(Width,Size.Y),FSlateLayoutTransform());
            FSlateDrawElement::MakeGradient(Draw,Layer+1,Geometry,Stops,Orient_Vertical,ESlateDrawEffect::None,FVector4f(2));
            // Thin warm edge fades into the same dark tail as the reference.
            FSlateDrawElement::MakeGradient(Draw,Layer+2,G.ToPaintGeometry(FVector2D(Width,1),FSlateLayoutTransform()),Stops,Orient_Vertical);
        }
        return Layer+2;
    }
private:
    TWeakObjectPtr<APlayerController> Player;
    float Display=1.f;double Clock=0;
};

class SControllerGlyph : public SLeafWidget
{
public:
    SLATE_BEGIN_ARGS(SControllerGlyph) {} SLATE_END_ARGS()
    void Construct(const FArguments&) {}
    virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(23,18); }
    virtual int32 OnPaint(const FPaintArgs&,const FGeometry& G,const FSlateRect&,FSlateWindowElementList& Draw,int32 Layer,const FWidgetStyle& Style,bool) const override
    {
        static const FSlateRoundedBoxBrush Body(FLinearColor::White,3.f);
        const FLinearColor White=Ink*Style.GetColorAndOpacityTint();
        auto Box=[&](FVector2D Position,FVector2D Size,FLinearColor Color)
        {
            FSlateDrawElement::MakeBox(Draw,Layer,G.ToPaintGeometry(Size,FSlateLayoutTransform(Position)),&Body,ESlateDrawEffect::None,Color);
        };
        Box(FVector2D(2,4),FVector2D(19,10),White);
        Box(FVector2D(1,8),FVector2D(6,9),White);
        Box(FVector2D(16,8),FVector2D(6,9),White);
        const FLinearColor Dark(.06f,.06f,.055f,White.A);
        Box(FVector2D(5,7),FVector2D(6,2),Dark); Box(FVector2D(7,5),FVector2D(2,6),Dark);
        Box(FVector2D(15,6),FVector2D(2,2),Dark); Box(FVector2D(17,9),FVector2D(2,2),Dark);
        return Layer;
    }
};

class SControlsOverlay : public SCompoundWidget
{
public:
    SLATE_BEGIN_ARGS(SControlsOverlay) {} SLATE_END_ARGS()
    void Construct(const FArguments&)
    {
        SetVisibility(EVisibility::HitTestInvisible);
        TSharedRef<SVerticalBox> Rows=SNew(SVerticalBox);
        Rows->AddSlot().AutoHeight().Padding(0,0,0,16)
        [
            SNew(SHorizontalBox)
            +SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(0,0,9,0)
            [SNew(SBox).WidthOverride(4).HeightOverride(24)[SNew(SBorder).BorderImage(&AccentBrush)]]
            +SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(0,0,7,0)[SNew(SControllerGlyph)]
            +SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)
            [SNew(STextBlock).Text(FText::FromString(TEXT("Управление"))).Font(FCoreStyle::GetDefaultFontStyle("Bold",16)).ColorAndOpacity(Ink)]
        ];
        AddRow(Rows,{TEXT("W"),TEXT("A"),TEXT("S"),TEXT("D")},TEXT("Движение"));
        AddRow(Rows,{TEXT("Shift")},TEXT("Бег"));
        AddRow(Rows,{TEXT("Ctrl")},TEXT("Присесть"),false);
        AddRow(Rows,{TEXT("Space")},TEXT("Прыжок"));
        AddRow(Rows,{TEXT("E")},TEXT("Взаимодействие"));
        AddRow(Rows,{TEXT("Q")},TEXT("Бросить"),false);
        AddRow(Rows,{TEXT("V")},TEXT("Сменить вид"));
        AddRow(Rows,{TEXT("1"),TEXT("2")},TEXT("Персонаж / Девушка"));
        AddRow(Rows,{TEXT("Tab")},TEXT("Задания"),false);
        Rows->AddSlot().AutoHeight().Padding(0,12,0,13)
        [SNew(SBox).HeightOverride(1)[SNew(SBorder).BorderImage(&DividerBrush)]];
        Rows->AddSlot().AutoHeight()
        [SNew(SHorizontalBox)
            +SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(0,0,10,0)[Key(TEXT("H"),true)]
            +SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)
            [SNew(STextBlock).Text(FText::FromString(TEXT("Скрыть подсказки"))).Font(FCoreStyle::GetDefaultFontStyle("Regular",13)).ColorAndOpacity(FLinearColor(.6f,.6f,.57f,1))]
        ];
        ChildSlot
        [SNew(SOverlay)
            +SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Center).Padding(28,0,0,0)
            [SAssignNew(Panel,SBox).WidthOverride(284)
                [SNew(SOverlay)
                    +SOverlay::Slot()[SNew(SBackgroundBlur).BlurStrength(5.f).CornerRadius(FVector4(9))]
                    +SOverlay::Slot()[SNew(SBorder).BorderImage(&PanelBrush).Padding(FMargin(17,15,17,16))[Rows]]]]
            +SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Center).Padding(18,0,0,0)
            [SAssignNew(Handle,SBorder).BorderImage(&PanelBrush).Padding(FMargin(10,8))
                [SNew(SHorizontalBox)
                    +SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(0,0,8,0)[Key(TEXT("H"),true)]
                    +SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)
                    [SNew(STextBlock).Text(FText::FromString(TEXT("Подсказки"))).Font(FCoreStyle::GetDefaultFontStyle("Regular",12)).ColorAndOpacity(Ink)]]]
        ];
        Animate(1.f);
    }
    void Toggle() { bShown=!bShown; }
    virtual void Tick(const FGeometry& Geometry,double Time,float Dt) override
    {
        SCompoundWidget::Tick(Geometry,Time,Dt);
        Progress=FMath::FInterpConstantTo(Progress,bShown?1.f:0.f,Dt,1.f/.26f);
        Animate(Progress);
    }
private:
    FSlateRoundedBoxBrush PanelBrush{FLinearColor(.018f,.018f,.015f,.81f),9.f};
    FSlateRoundedBoxBrush KeyBrush{FLinearColor(.035f,.035f,.03f,.25f),3.f,FLinearColor(.73f,.73f,.69f,.9f),1.f};
    FSlateRoundedBoxBrush AccentBrush{FLinearColor(.94f,.57f,.055f,1.f),1.f};
    FSlateRoundedBoxBrush DividerBrush{FLinearColor(.75f,.75f,.7f,.19f),0.f};
    TSharedPtr<SBox> Panel;
    TSharedPtr<SBorder> Handle;
    bool bShown=true;
    float Progress=1.f;
    TSharedRef<SWidget> Key(const FString& Label,bool Active)
    {
        const float Width=Label.Len()==1?20.f:(Label==TEXT("Space")?53.f:44.f);
        return SNew(SBox).WidthOverride(Width).HeightOverride(23)
        [SNew(SBorder).BorderImage(&KeyBrush).Padding(0).HAlign(HAlign_Center).VAlign(VAlign_Center)
            [SNew(STextBlock).Text(FText::FromString(Label)).Font(FCoreStyle::GetDefaultFontStyle("Regular",11)).ColorAndOpacity(Active?Ink:Muted)]];
    }
    void AddRow(TSharedRef<SVerticalBox> Rows,std::initializer_list<const TCHAR*> Keys,const TCHAR* Label,bool Active=true)
    {
        TSharedRef<SHorizontalBox> KeyGroup=SNew(SHorizontalBox);
        for(const TCHAR* K:Keys) KeyGroup->AddSlot().AutoWidth().Padding(0,0,3,0)[Key(K,Active)];
        Rows->AddSlot().AutoHeight()
        [SNew(SBox).HeightOverride(34)
            [SNew(SHorizontalBox)
                +SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[SNew(SBox).WidthOverride(99)[KeyGroup]]
                +SHorizontalBox::Slot().FillWidth(1).VAlign(VAlign_Center)
                [SNew(STextBlock).Text(FText::FromString(Label)).Font(FCoreStyle::GetDefaultFontStyle("Regular",13)).ColorAndOpacity(Active?FLinearColor(.71f,.71f,.68f,1):Muted)]]];
    }
    void Animate(float Value)
    {
        const float Ease=Value*Value*(3.f-2.f*Value);
        Panel->SetRenderTransform(FSlateRenderTransform(FVector2D(-324.f*(1.f-Ease),0)));
        Panel->SetRenderOpacity(Ease);
        Panel->SetVisibility(Value<=0.f?EVisibility::Hidden:EVisibility::HitTestInvisible);
        Handle->SetRenderOpacity(1.f-Ease);
        Handle->SetVisibility(Value>=1.f?EVisibility::Hidden:EVisibility::HitTestInvisible);
    }
};
}

AGlistControlsHUD::AGlistControlsHUD() { PrimaryActorTick.bCanEverTick=true; }
void AGlistControlsHUD::AttachControls()
{
    APlayerController* PC=GetOwningPlayerController();
    if(ControlsWidget.IsValid()||!PC||!PC->IsLocalController()||!PC->GetLocalPlayer()||!PC->GetWorld()->GetGameViewport()) return;
    ControlsWidget=SNew(SControlsOverlay);
    PC->GetWorld()->GetGameViewport()->AddViewportWidgetForPlayer(PC->GetLocalPlayer(),ControlsWidget.ToSharedRef(),20);
    GateHintWidget=MakeGlistInteractionHint(PC);
    PC->GetWorld()->GetGameViewport()->AddViewportWidgetForPlayer(PC->GetLocalPlayer(),GateHintWidget.ToSharedRef(),21);
    StaminaWidget=SNew(SOverlay)
        +SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Bottom).Padding(28,0,0,30)
        [SNew(SBox).WidthOverride(390).HeightOverride(24)[SNew(SStaminaMeter).Player(PC)]];
    PC->GetWorld()->GetGameViewport()->AddViewportWidgetForPlayer(PC->GetLocalPlayer(),StaminaWidget.ToSharedRef(),20);
    PullUpWidget = MakeGlistPullUpPrompt(PC);
    PC->GetWorld()->GetGameViewport()->AddViewportWidgetForPlayer(PC->GetLocalPlayer(), PullUpWidget.ToSharedRef(), 22);
}
void AGlistControlsHUD::Tick(float Dt)
{
    Super::Tick(Dt);
    AttachControls();
    const auto* PC=GetOwningPlayerController();
    if (!PC) return;
    const auto* User=Cast<AGlistCharacter>(PC->GetPawn());
    const bool Paused=User&&User->IsPauseMenuOpen();
    const auto* Settings=UGlistGameplaySettings::Get();
    const bool ControlsVisible=!Paused&&(!User||!User->GetPullUpBar())&&Settings->bHUD&&Settings->bTutorials;
    if(ControlsWidget.IsValid())ControlsWidget->SetVisibility(ControlsVisible?EVisibility::HitTestInvisible:EVisibility::Hidden);
    if(GateHintWidget.IsValid())GateHintWidget->SetVisibility(!Paused&&Settings->bHUD?EVisibility::HitTestInvisible:EVisibility::Hidden);
    if(StaminaWidget.IsValid())StaminaWidget->SetVisibility(User&&!Paused&&!User->IsGateKeypadOpen()&&Settings->bHUD?EVisibility::HitTestInvisible:EVisibility::Hidden);
    if(ControlsVisible && ControlsWidget.IsValid() && GetOwningPlayerController()->WasInputKeyJustPressed(EKeys::H))
        StaticCastSharedPtr<SControlsOverlay>(ControlsWidget)->Toggle();
}
void AGlistControlsHUD::DrawHUD()
{
    Super::DrawHUD();
    const auto* PC=GetOwningPlayerController();const auto* User=PC?Cast<AGlistCharacter>(PC->GetPawn()):nullptr;
    const auto* Settings=UGlistGameplaySettings::Get();
    if(Canvas&&User&&Settings->bHUD&&Settings->bCrosshair&&!User->IsPauseMenuOpen()&&!User->IsGateKeypadOpen()&&!User->GetPullUpBar())
        DrawRect(FLinearColor(.85f,.82f,.72f,.75f),Canvas->SizeX*.5f-1,Canvas->SizeY*.5f-1,2,2);
}
void AGlistControlsHUD::EndPlay(const EEndPlayReason::Type Reason)
{
    if (PullUpWidget.IsValid())
    {
        if (APlayerController* PC = GetOwningPlayerController())
            if (PC->GetLocalPlayer() && PC->GetWorld()->GetGameViewport())
                PC->GetWorld()->GetGameViewport()->RemoveViewportWidgetForPlayer(PC->GetLocalPlayer(), PullUpWidget.ToSharedRef());
        PullUpWidget.Reset();
    }
    if(StaminaWidget.IsValid())
    {
        if(APlayerController* PC=GetOwningPlayerController())
            if(PC->GetLocalPlayer()&&PC->GetWorld()->GetGameViewport())PC->GetWorld()->GetGameViewport()->RemoveViewportWidgetForPlayer(PC->GetLocalPlayer(),StaminaWidget.ToSharedRef());
        StaminaWidget.Reset();
    }
    if(GateHintWidget.IsValid())
    {
        if(APlayerController* PC=GetOwningPlayerController())
            if(PC->GetLocalPlayer()&&PC->GetWorld()->GetGameViewport())PC->GetWorld()->GetGameViewport()->RemoveViewportWidgetForPlayer(PC->GetLocalPlayer(),GateHintWidget.ToSharedRef());
        GateHintWidget.Reset();
    }
    if(ControlsWidget.IsValid())
    {
        if(APlayerController* PC=GetOwningPlayerController())
            if(PC->GetLocalPlayer() && PC->GetWorld()->GetGameViewport())
                PC->GetWorld()->GetGameViewport()->RemoveViewportWidgetForPlayer(PC->GetLocalPlayer(),ControlsWidget.ToSharedRef());
        ControlsWidget.Reset();
    }
    Super::EndPlay(Reason);
}
