#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GlistLocomotionTestProbe.generated.h"
class UCameraComponent;

/** Only active on a validation map with an explicit command-line test flag. */
UCLASS(NotBlueprintable)
class GLISTPRISON_API AGlistLocomotionTestProbe : public AActor
{
    GENERATED_BODY()
public:
    AGlistLocomotionTestProbe();
    virtual void BeginPlay() override;
    virtual void Tick(float Dt) override;
private:
    float StartTime=-1.f, LastLog=-1.f;
    int32 PreviousPhase=-1;
    float MaxWalk=0.f, MaxDiagonal=0.f, MaxRun=0.f, MaxLean=0.f, MaxIK=0.f, MaxRampTilt=0.f, MaxAim=0.f;
    bool bSawRise=false,bSawFall=false,bSawLand=false,bSawTurn=false,bRemoteMoving=false,bFinished=false;
    UPROPERTY() TObjectPtr<UCameraComponent> ReviewCamera;
    float PhaseStart=0.f,CameraFloor=0.f,JumpBase=0.f,MaxJumpHeight=0.f,MaxPoseStep=0.f,StopDistance=0.f,StopTime=-1.f;
    FVector BrakeStart,PreviousPose;
    bool bHavePose=false;
    int32 ShotIndex=0;
    bool bSawBackFlight=false,bSawRepeatJump=false;
    float PreviousLandingClipTime = 0.f;
    bool bSawRecoveryBlend = false;
};
