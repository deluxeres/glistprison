#include "GlistCellDoorTestProbe.h"
#include "GlistCellDoorControl.h"
#include "GlistCharacter.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerInput.h"
#include "Components/CapsuleComponent.h"
#include "Components/SceneComponent.h"
#include "Kismet/GameplayStatics.h"
#include "EngineUtils.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "HAL/PlatformMisc.h"

AGlistCellDoorTestProbe::AGlistCellDoorTestProbe() { PrimaryActorTick.bCanEverTick=true; }
void AGlistCellDoorTestProbe::BeginPlay()
{
    Super::BeginPlay();
    SetActorTickEnabled(FParse::Param(FCommandLine::Get(),TEXT("GlistCellDoorTest"))||FParse::Param(FCommandLine::Get(),TEXT("GlistCellDoorNetTest")));
}
void AGlistCellDoorTestProbe::PressE() { PC->InputKey(FInputKeyParams(EKeys::E,IE_Pressed,1.0)); bRelease=true; }
void AGlistCellDoorTestProbe::AimAtPanel()
{
    FVector Eye; FRotator Rotation; Character->GetActorEyesViewPoint(Eye,Rotation);
    PC->SetControlRotation((Control->GetInteractionLocation()-Eye).Rotation());
}
void AGlistCellDoorTestProbe::NextPhase() { ++Phase; PhaseTime=0; }
bool AGlistCellDoorTestProbe::CheckPositions(float Progress) const
{
    for(const auto& Part:Parts) if(!Part.Key.IsValid()||!Part.Key->GetActorLocation().Equals(Part.Value+Control->Travel*Progress,.1)) return false;
    return true;
}
void AGlistCellDoorTestProbe::SpawnBlocker()
{
    FActorSpawnParameters Params; Params.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
    Blocker=GetWorld()->SpawnActor<ACharacter>(ACharacter::StaticClass(),Control->GetFirstPassageBounds().GetCenter(),FRotator::ZeroRotator,Params);
}
void AGlistCellDoorTestProbe::Finish(bool Pass,const TCHAR* Reason)
{
    bFinished=true;
    if(Blocker) Blocker->Destroy();
    UE_LOG(LogTemp,Display,TEXT("GLIST_CELL_TEST result=%s reason=%s parts=%d greenBlink=%d/%d redBlink=%d/%d"),Pass?TEXT("PASS"):TEXT("FAIL"),Reason,Parts.Num(),bGreenOn,bGreenOff,bRedOn,bRedOff);
    if(!FParse::Param(FCommandLine::Get(),TEXT("GlistCellDoorTestKeepAlive"))) FPlatformMisc::RequestExitWithStatus(false,Pass?0:1);
}
void AGlistCellDoorTestProbe::Tick(float Dt)
{
    Super::Tick(Dt);
    if(FParse::Param(FCommandLine::Get(),TEXT("GlistCellDoorNetTest"))) { RunNetworkTest(Dt); return; }
    if(bFinished) return;
    TotalTime+=Dt; PhaseTime+=Dt;
    if(TotalTime>25.f) { Finish(false,TEXT("timeout")); return; }
    if(!PC) PC=UGameplayStatics::GetPlayerController(GetWorld(),0);
    if(!Character&&PC) Character=Cast<AGlistCharacter>(PC->GetPawn());
    if(!Control) for(TActorIterator<AGlistCellDoorControl> It(GetWorld());It;++It) { Control=*It; break; }
    if(!PC||!Character||!Control||TotalTime<.6f) return;
    if(bRelease) { PC->InputKey(FInputKeyParams(EKeys::E,IE_Released,0.0)); bRelease=false; }
    if(Phase==0)
    {
        for(TActorIterator<AActor> It(GetWorld());It;++It) if(It->ActorHasTag(TEXT("CellRelease.Moving"))) Parts.Add({*It,It->GetActorLocation()});
        if(Parts.IsEmpty()) { Finish(false,TEXT("no_doors")); return; }
        const FVector OldAnchor=Control->GetInteractionLocation();
        Control->Panel->GetRootComponent()->SetMobility(EComponentMobility::Movable);
        Control->Panel->AddActorWorldOffset(FVector(60,0,0));
        if(!Control->GetInteractionLocation().Equals(OldAnchor+FVector(60,0,0),.1)) { Finish(false,TEXT("panel_attachment")); return; }
        const FVector Target=Control->GetInteractionLocation();
        NearPosition=Target+Control->Panel->GetActorRightVector()*130.f;
        FHitResult Floor; FCollisionQueryParams Params; Params.AddIgnoredActor(Character);
        if(GetWorld()->LineTraceSingleByChannel(Floor,NearPosition+FVector(0,0,60),NearPosition-FVector(0,0,400),ECC_Visibility,Params)) NearPosition.Z=Floor.ImpactPoint.Z+Character->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()+2.3f;
        Character->SetActorLocation(NearPosition+FVector(600,0,0),false,nullptr,ETeleportType::TeleportPhysics);
        AimAtPanel(); PressE(); NextPhase(); return;
    }
    if(Phase==1&&PhaseTime>.4f)
    {
        if(Control->GetPhase()!=ECellDoorPhase::Closed) { Finish(false,TEXT("remote_interaction_allowed")); return; }
        Character->SetActorLocation(NearPosition,false,nullptr,ETeleportType::TeleportPhysics);
        AimAtPanel();
        if(!Control->CanInteract(Character)) { Finish(false,TEXT("near_panel_unreachable")); return; }
        PressE(); NextPhase(); return;
    }
    if(Phase==2)
    {
        if(Control->GetPhase()==ECellDoorPhase::Opening) { bGreenOn|=Control->IsGreenLit(); bGreenOff|=!Control->IsGreenLit(); }
        if(PhaseTime>2.2f)
        {
            if(Control->GetPhase()!=ECellDoorPhase::Open||!CheckPositions(1)||!bGreenOn||!bGreenOff) { Finish(false,TEXT("open_or_green_blink")); return; }
            AimAtPanel(); PressE(); NextPhase(); return;
        }
    }
    if(Phase==3)
    {
        if(Control->GetPhase()==ECellDoorPhase::Closing) { bRedOn|=Control->IsRedLit(); bRedOff|=!Control->IsRedLit(); }
        if(PhaseTime>2.2f)
        {
            if(Control->GetPhase()!=ECellDoorPhase::Closed||!CheckPositions(0)||!bRedOn||!bRedOff) { Finish(false,TEXT("close_or_red_blink")); return; }
            AimAtPanel(); PressE(); NextPhase(); return;
        }
    }
    if(Phase==4&&PhaseTime>2.2f) { SpawnBlocker(); AimAtPanel(); PressE(); NextPhase(); return; }
    if(Phase==5&&PhaseTime>.4f)
    {
        if(Control->GetPhase()!=ECellDoorPhase::Open) { Finish(false,TEXT("occupied_passage_closed")); return; }
        Blocker->Destroy(); Blocker=nullptr; AimAtPanel(); PressE(); NextPhase(); return;
    }
    if(Phase==6&&Control->GetPhase()==ECellDoorPhase::Closing&&Control->GetProgress()<.7f) { SpawnBlocker(); NextPhase(); return; }
    if(Phase==7&&PhaseTime>2.2f)
        Finish(Control->GetPhase()==ECellDoorPhase::Open&&CheckPositions(1),TEXT("E_input_moved_panel_blink_and_safety"));
}

void AGlistCellDoorTestProbe::RunNetworkTest(float Dt)
{
    if(bFinished||GetNetMode()!=NM_Client) return;
    TotalTime+=Dt; PhaseTime+=Dt;
    if(TotalTime>20.f) { Finish(false,TEXT("network_timeout")); return; }
    if(!PC) PC=UGameplayStatics::GetPlayerController(GetWorld(),0);
    if(!Character&&PC) Character=Cast<AGlistCharacter>(PC->GetPawn());
    if(!Control) for(TActorIterator<AGlistCellDoorControl> It(GetWorld());It;++It) { Control=*It; break; }
    if(!PC||!Character||!Control||TotalTime<.7f) return;
    if(bRelease) { PC->InputKey(FInputKeyParams(EKeys::E,IE_Released,0.0)); bRelease=false; }
    if(Phase==0)
    {
        for(TActorIterator<AActor> It(GetWorld());It;++It) if(It->ActorHasTag(TEXT("CellRelease.Moving"))) Parts.Add({*It,It->GetActorLocation()});
        AimAtPanel();
        if(!Control->CanInteract(Character)) { Finish(false,TEXT("network_panel_unreachable")); return; }
        PressE(); NextPhase(); return;
    }
    if(Phase==1)
    {
        if(Control->GetPhase()==ECellDoorPhase::Opening) { bGreenOn|=Control->IsGreenLit(); bGreenOff|=!Control->IsGreenLit(); }
        if(PhaseTime>2.8f)
        {
            if(Control->GetPhase()!=ECellDoorPhase::Open||!CheckPositions(1)||!bGreenOn||!bGreenOff) { Finish(false,TEXT("network_open")); return; }
            AimAtPanel(); PressE(); NextPhase(); return;
        }
    }
    if(Phase==2)
    {
        if(Control->GetPhase()==ECellDoorPhase::Closing) { bRedOn|=Control->IsRedLit(); bRedOff|=!Control->IsRedLit(); }
        if(PhaseTime>2.8f) Finish(Control->GetPhase()==ECellDoorPhase::Closed&&CheckPositions(0)&&bRedOn&&bRedOff,TEXT("client_E_server_motion_replicated_blink"));
    }
}
