#include "GlistRoomDoorTestProbe.h"
#include "GlistRoomDoor.h"
#include "GlistCharacter.h"
#include "Components/StaticMeshComponent.h"
#include "Components/CapsuleComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerInput.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "EngineUtils.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "HAL/PlatformMisc.h"
AGlistRoomDoorTestProbe::AGlistRoomDoorTestProbe() { PrimaryActorTick.bCanEverTick=true; }
void AGlistRoomDoorTestProbe::BeginPlay()
{
    Super::BeginPlay();bNet=FParse::Param(FCommandLine::Get(),TEXT("GlistRoomDoorNetTest"));
    SetActorTickEnabled(bNet||FParse::Param(FCommandLine::Get(),TEXT("GlistRoomDoorTest")));
}
void AGlistRoomDoorTestProbe::Aim()
{
    FVector Eye;FRotator R;Character->GetActorEyesViewPoint(Eye,R);
    PC->SetControlRotation((Door->GetInteractionLocation()-Eye).Rotation());
}
void AGlistRoomDoorTestProbe::PressE() { PC->InputKey(FInputKeyParams(EKeys::E,IE_Pressed,1.0));bRelease=true; }
void AGlistRoomDoorTestProbe::Next() { ++Phase;PhaseTime=0; }
void AGlistRoomDoorTestProbe::Finish(bool Pass,const TCHAR* Reason)
{
    bFinished=true;if(Blocker)Blocker->Destroy();
    UE_LOG(LogTemp,Display,TEXT("GLIST_ROOM_DOOR_TEST result=%s reason=%s intermediate=%d angle=%.2f net=%d"),Pass?TEXT("PASS"):TEXT("FAIL"),Reason,bSawIntermediate,Door?Door->GetAngle():0,bNet);
    if(!FParse::Param(FCommandLine::Get(),TEXT("GlistRoomDoorTestKeepAlive")))FPlatformMisc::RequestExitWithStatus(false,Pass?0:1);
}
void AGlistRoomDoorTestProbe::Tick(float Dt)
{
    Super::Tick(Dt);if(bFinished||(bNet&&GetNetMode()!=NM_Client))return;
    Total+=Dt;PhaseTime+=Dt;if(Total>25) {Finish(false,TEXT("timeout"));return;}
    if(!PC)PC=UGameplayStatics::GetPlayerController(GetWorld(),0);
    if(PC&&!Character)Character=Cast<AGlistCharacter>(PC->GetPawn());
    if(!Door)for(TActorIterator<AGlistRoomDoor> It(GetWorld());It;++It){Door=*It;break;}
    if(!PC||!Character||!Door||Total<1)return;
    if(bRelease){PC->InputKey(FInputKeyParams(EKeys::E,IE_Released,0.0));bRelease=false;}
    if(Phase>0&&!Door->Frame->GetComponentTransform().Equals(InitialFrame,.01)) {Finish(false,TEXT("frame_moved"));return;}
    if(Phase==0)
    {
        InitialFrame=Door->Frame->GetComponentTransform();
        if(FMath::Abs(Door->Leaf->Bounds.Origin.Y-Door->Frame->Bounds.Origin.Y)>1.f){Finish(false,TEXT("closed_leaf_alignment"));return;}
        if(bNet) {Aim();PressE();Phase=2;PhaseTime=0;return;}
        FVector Far=Door->GetActorLocation()-Door->GetActorForwardVector()*600;Far.Z=92;
        Character->SetActorLocation(Far,false,nullptr,ETeleportType::TeleportPhysics);Aim();PressE();Next();return;
    }
    if(Phase==1&&PhaseTime>.4)
    {
        if(FMath::Abs(Door->GetAngle())>.1){Finish(false,TEXT("far_interaction"));return;}
        FVector Near=Door->GetActorLocation()-Door->GetActorForwardVector()*160;Near.Z=92;
        Character->SetActorLocation(Near,false,nullptr,ETeleportType::TeleportPhysics);Aim();
        if(!Door->CanInteract(Character)){Finish(false,TEXT("front_unreachable"));return;}
        PressE();Next();return;
    }
    if(Phase==2)
    {
        bSawIntermediate|=FMath::Abs(Door->GetAngle())>5&&FMath::Abs(Door->GetAngle())<85;
        if(PhaseTime>1.8)
        {
            if(Door->GetAngle()<90||!bSawIntermediate){Finish(false,TEXT("front_open"));return;}
            Aim();
            if(!Door->CanInteract(Character)){Finish(false,TEXT("open_leaf_unreachable"));return;}
            PressE();Next();return;
        }
    }
    if(Phase==3&&PhaseTime>1.8)
    {
        if(FMath::Abs(Door->GetAngle())>.1){Finish(false,TEXT("front_close"));return;}
        if(bNet){Finish(true,TEXT("client_E_replicated_open_close_fixed_frame"));return;}
        FVector Back=Door->GetActorLocation()+Door->GetActorForwardVector()*160;Back.Z=92;
        Character->SetActorLocation(Back,false,nullptr,ETeleportType::TeleportPhysics);Aim();PressE();Next();return;
    }
    if(Phase==4&&PhaseTime>1.8)
    {
        if(Door->GetAngle()>-90){Finish(false,TEXT("back_open"));return;}
        Aim();PressE();Next();return;
    }
    if(Phase==5&&FMath::Abs(Door->GetAngle())<65&&FMath::Abs(Door->GetAngle())>15)
    {
        FVector P=Door->GetActorLocation();P.Z=90;
        FActorSpawnParameters Params;Params.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
        Blocker=GetWorld()->SpawnActor<ACharacter>(ACharacter::StaticClass(),P,FRotator::ZeroRotator,Params);
        Blocker->GetCharacterMovement()->DisableMovement();Next();return;
    }
    if(Phase==6&&PhaseTime>1.8)
    {
        if(Door->GetAngle()>-90){Finish(false,TEXT("occupied_closing"));return;}
        Blocker->Destroy();Blocker=nullptr;Aim();PressE();Next();return;
    }
    if(Phase==7&&PhaseTime>1.8)Finish(FMath::Abs(Door->GetAngle())<.1,TEXT("E_both_sides_easing_fixed_frame_pawn_safety"));
}
