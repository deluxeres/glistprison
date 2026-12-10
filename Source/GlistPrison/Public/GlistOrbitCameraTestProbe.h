#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GlistOrbitCameraTestProbe.generated.h"
UCLASS()
class GLISTPRISON_API AGlistOrbitCameraTestProbe : public AActor
{
    GENERATED_BODY()
public:
    AGlistOrbitCameraTestProbe();
    virtual void BeginPlay() override;
    virtual void Tick(float Dt) override;
private:
    float Time=0, InitialYaw=0, MaxBodyDrift=0, MaxCameraError=0;
    int32 Phase=0;
    bool bDone=false;
    bool bReleaseV=false;
    void Finish(bool bPass,const TCHAR* Reason);
};
