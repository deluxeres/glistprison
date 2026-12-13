#include "GlistCellDoorControl.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/TextRenderComponent.h"
#include "Engine/TextRenderActor.h"
#include "GameFramework/Character.h"
#include "GameFramework/GameStateBase.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Net/UnrealNetwork.h"
#include "UObject/ConstructorHelpers.h"
#include "EngineUtils.h"

AGlistCellDoorControl::AGlistCellDoorControl()
{
    PrimaryActorTick.bCanEverTick=true;
    bReplicates=true;
    bAlwaysRelevant=true;
    SetReplicateMovement(false);
    SetNetUpdateFrequency(15.f);
    ControlRoot=CreateDefaultSubobject<USceneComponent>(TEXT("ControlRoot")); SetRootComponent(ControlRoot);
    InteractionPoint=CreateDefaultSubobject<USceneComponent>(TEXT("InteractionPoint")); InteractionPoint->SetupAttachment(ControlRoot);
    InteractionPoint->SetRelativeLocation(FVector(0,7,0));
    GreenLamp=CreateDefaultSubobject<UStaticMeshComponent>(TEXT("GreenLamp")); GreenLamp->SetupAttachment(ControlRoot);
    RedLamp=CreateDefaultSubobject<UStaticMeshComponent>(TEXT("RedLamp")); RedLamp->SetupAttachment(ControlRoot);
    static ConstructorHelpers::FObjectFinder<UStaticMesh> Sphere(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
    for(auto* Lamp:{GreenLamp.Get(),RedLamp.Get()})
    {
        Lamp->SetStaticMesh(Sphere.Object);
        Lamp->SetCollisionProfileName(TEXT("NoCollision"));
        Lamp->SetCastShadow(false);
        Lamp->SetAbsolute(false,false,true);
        Lamp->SetWorldScale3D(FVector(.012f));
    }
    RedLamp->SetRelativeLocation(FVector(-14,5.5f,27));
    GreenLamp->SetRelativeLocation(FVector(-3,5.5f,27));
    GreenLight=CreateDefaultSubobject<UPointLightComponent>(TEXT("GreenLight")); GreenLight->SetupAttachment(GreenLamp);
    RedLight=CreateDefaultSubobject<UPointLightComponent>(TEXT("RedLight")); RedLight->SetupAttachment(RedLamp);
    for(auto* Light:{GreenLight.Get(),RedLight.Get()})
    {
        Light->SetAttenuationRadius(20);
        Light->SetCastShadows(false);
        Light->SetIntensity(0);
    }
    GreenLight->SetLightColor(FLinearColor(.025f,.8f,.08f));
    RedLight->SetLightColor(FLinearColor(1.f,.012f,.004f));
}
void AGlistCellDoorControl::BeginPlay()
{
    Super::BeginPlay();
    if(Panel)
    {
        // Seat the indicator lenses on the panel's actual collision surface.
        const FVector Front=Panel->GetActorRightVector();
        FCollisionQueryParams Params(SCENE_QUERY_STAT(GlistPanelLamps),true,this);
        for(auto* Lamp:{RedLamp.Get(),GreenLamp.Get()})
        {
            FHitResult Hit; const FVector P=Lamp->GetComponentLocation();
            if(GetWorld()->LineTraceSingleByChannel(Hit,P+Front*20,P-Front*20,ECC_Visibility,Params)&&Hit.GetActor()==Panel)
                Lamp->SetWorldLocation(Hit.ImpactPoint+Hit.ImpactNormal*.35f);
        }
    }
    for(TActorIterator<AActor> It(GetWorld());It;++It)
    {
        AActor* A=*It;
        if(A->ActorHasTag(TEXT("CellRelease.Moving")))
        {
            Parts.Add({A,A->GetActorLocation()});
            TInlineComponentArray<UPrimitiveComponent*> Components(A);
            for(auto* C:Components) C->SetMobility(EComponentMobility::Movable);
        }
        if(A->ActorHasTag(TEXT("CellRelease.Collision"))) Passages.Add(A->GetComponentsBoundingBox(false));
        if(A->ActorHasTag(TEXT("CellRelease.Help"))) HelpLabels.Add(A);
        if(A->ActorHasTag(TEXT("CellRelease.Status"))) StatusLabels.Add(A);
    }
    if(IndicatorMaterial)
    {
        GreenMaterial=UMaterialInstanceDynamic::Create(IndicatorMaterial,this);
        RedMaterial=UMaterialInstanceDynamic::Create(IndicatorMaterial,this);
        GreenMaterial->SetVectorParameterValue(TEXT("Tint"),FLinearColor(.015f,.8f,.055f));
        RedMaterial->SetVectorParameterValue(TEXT("Tint"),FLinearColor(1.f,.012f,.004f));
        GreenLamp->SetMaterial(0,GreenMaterial); RedLamp->SetMaterial(0,RedMaterial);
    }
    ApplyMotion(); UpdateIndicators(); UpdateText(true);
    UE_LOG(LogTemp,Display,TEXT("GLIST_CELL_CONTROL_READY parts=%d passages=%d panel=%s key=E"),Parts.Num(),Passages.Num(),*GetNameSafe(Panel));
}
double AGlistCellDoorControl::ServerTime() const
{
    const auto* State=GetWorld()->GetGameState();
    return State ? State->GetServerWorldTimeSeconds() : GetWorld()->GetTimeSeconds();
}
float AGlistCellDoorControl::GetProgress() const
{
    const float Distance=FMath::Abs(Motion.To-Motion.From);
    if(Distance<UE_SMALL_NUMBER) return Motion.To;
    const float T=FMath::Clamp(float((ServerTime()-Motion.StartTime)/(FMath::Max(.2f,OpenDuration)*Distance)),0.f,1.f);
    return FMath::Lerp(Motion.From,Motion.To,T);
}
FVector AGlistCellDoorControl::GetInteractionLocation() const { return InteractionPoint->GetComponentLocation(); }
bool AGlistCellDoorControl::CanInteract(const ACharacter* Character) const
{
    if(!Character||!Panel||Parts.IsEmpty()||Character->GetWorld()!=GetWorld()||!Character->IsPlayerControlled()) return false;
    FVector Eye; FRotator Rotation; Character->GetActorEyesViewPoint(Eye,Rotation);
    const FVector Offset=GetInteractionLocation()-Eye;
    if(Offset.SizeSquared()>FMath::Square(InteractionRange)||FVector::DotProduct(Rotation.Vector(),Offset.GetSafeNormal())<.65f) return false;
    FHitResult Hit; FCollisionQueryParams Params(SCENE_QUERY_STAT(GlistPanelInteract),true,Character); Params.AddIgnoredActor(this);
    return !GetWorld()->LineTraceSingleByChannel(Hit,Eye,GetInteractionLocation(),ECC_Visibility,Params)||Hit.GetActor()==Panel;
}
bool AGlistCellDoorControl::IsPassageOccupied() const
{
    for(TActorIterator<ACharacter> It(GetWorld());It;++It)
    {
        if(It->IsActorBeingDestroyed()||!It->GetCapsuleComponent()->IsCollisionEnabled()) continue;
        const FBox Body=It->GetCapsuleComponent()->Bounds.GetBox();
        for(const FBox& Passage:Passages) if(Passage.ExpandBy(FVector(8,5,0)).Intersect(Body)) return true;
    }
    return false;
}
FBox AGlistCellDoorControl::GetFirstPassageBounds() const { return Passages.IsEmpty()?FBox(ForceInit):Passages[0]; }
bool AGlistCellDoorControl::TryToggle(ACharacter* Character)
{
    if(!HasAuthority()||!CanInteract(Character)||Motion.Phase==ECellDoorPhase::Opening||Motion.Phase==ECellDoorPhase::Closing) return false;
    if(Motion.Phase==ECellDoorPhase::Open && IsPassageOccupied())
    {
        bBlocked=true; UpdateText(true); return false;
    }
    bBlocked=false;
    StartMotion(Motion.Phase==ECellDoorPhase::Open?0.f:1.f);
    return true;
}
void AGlistCellDoorControl::StartMotion(float Goal)
{
    const float Progress=GetProgress();
    Motion.From=Progress; Motion.To=Goal; Motion.StartTime=ServerTime();
    Motion.Phase=Goal>Progress?ECellDoorPhase::Opening:ECellDoorPhase::Closing;
    ForceNetUpdate(); UpdateText(true);
    UE_LOG(LogTemp,Display,TEXT("GLIST_CELL_CONTROL_%s"),Goal>.5f?TEXT("OPENING"):TEXT("CLOSING"));
}
void AGlistCellDoorControl::ApplyMotion()
{
    const float P=GetProgress(); const float Smooth=P*P*(3.f-2.f*P);
    for(const FPart& Part:Parts) if(AActor* A=Part.Actor.Get()) A->SetActorLocation(Part.Closed+Travel*Smooth,false,nullptr,ETeleportType::TeleportPhysics);
}
void AGlistCellDoorControl::UpdateIndicators()
{
    const bool Opening=Motion.Phase==ECellDoorPhase::Opening,Closing=Motion.Phase==ECellDoorPhase::Closing;
    const bool Pulse=FMath::Fmod(FMath::Max(0.,ServerTime()-Motion.StartTime),.5)<.25;
    bGreenLit=Motion.Phase==ECellDoorPhase::Open||(Opening&&Pulse);
    bRedLit=Motion.Phase==ECellDoorPhase::Closed||(Closing&&Pulse);
    if(GreenMaterial) GreenMaterial->SetScalarParameterValue(TEXT("Glow"),bGreenLit?8.f:.025f);
    if(RedMaterial) RedMaterial->SetScalarParameterValue(TEXT("Glow"),bRedLit?8.f:.025f);
    GreenLight->SetIntensity(bGreenLit?.6f:0.f); RedLight->SetIntensity(bRedLit?.6f:0.f);
}
void AGlistCellDoorControl::UpdateText(bool Force)
{
    if(GetNetMode()==NM_DedicatedServer)return;
    if(!Force&&LastTextPhase==Motion.Phase) return;
    LastTextPhase=Motion.Phase;
    const bool Open=Motion.Phase==ECellDoorPhase::Open;
    for(auto& Label:HelpLabels) if(auto* Text=Cast<ATextRenderActor>(Label.Get()))
        Text->GetTextRender()->SetText(FText::FromString(Open?TEXT("E  CLOSE ALL CELLS"):TEXT("E  OPEN ALL CELLS")));
    const TCHAR* State=bBlocked?TEXT("KEEP CLEAR"):(Motion.Phase==ECellDoorPhase::Opening?TEXT("OPENING"):(Motion.Phase==ECellDoorPhase::Closing?TEXT("CLOSING"):(Open?TEXT("CELLS OPEN"):TEXT("LOCKED"))));
    for(auto& Label:StatusLabels) if(auto* Text=Cast<ATextRenderActor>(Label.Get()))
    {
        Text->GetTextRender()->SetText(FText::FromString(State));
        Text->GetTextRender()->SetTextRenderColor(Open||Motion.Phase==ECellDoorPhase::Opening?FColor(111,245,143):FColor(243,113,91));
    }
}
void AGlistCellDoorControl::Tick(float Dt)
{
    Super::Tick(Dt);
    if(HasAuthority())
    {
        if(bBlocked&&Motion.Phase==ECellDoorPhase::Open&&!IsPassageOccupied()) { bBlocked=false; UpdateText(true); }
        if(Motion.Phase==ECellDoorPhase::Closing && IsPassageOccupied()) { bBlocked=true; StartMotion(1.f); }
        const bool Moving=Motion.Phase==ECellDoorPhase::Opening||Motion.Phase==ECellDoorPhase::Closing;
        if(Moving&&FMath::IsNearlyEqual(GetProgress(),Motion.To,.0001f))
        {
            Motion.Phase=Motion.To>.5f?ECellDoorPhase::Open:ECellDoorPhase::Closed;
            Motion.From=Motion.To; ForceNetUpdate(); UpdateText(true);
            UE_LOG(LogTemp,Display,TEXT("GLIST_CELL_CONTROL_%s"),Motion.To>.5f?TEXT("OPEN"):TEXT("CLOSED"));
        }
    }
    ApplyMotion(); UpdateIndicators(); UpdateText();
}
void AGlistCellDoorControl::OnRep_Motion() { ApplyMotion(); UpdateIndicators(); UpdateText(true); }
void AGlistCellDoorControl::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(AGlistCellDoorControl,Motion);
}
