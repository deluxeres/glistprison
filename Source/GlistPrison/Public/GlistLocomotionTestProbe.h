#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GlistLocomotionTestProbe.generated.h"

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
};
