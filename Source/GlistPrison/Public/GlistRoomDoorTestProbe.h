#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GlistRoomDoorTestProbe.generated.h"
class AGlistRoomDoor;
class AGlistCharacter;
class APlayerController;
class ACharacter;
UCLASS()
class GLISTPRISON_API AGlistRoomDoorTestProbe : public AActor
{
    GENERATED_BODY()
public:
    AGlistRoomDoorTestProbe();
    virtual void BeginPlay() override;
    virtual void Tick(float Dt) override;
private:
    UPROPERTY() TObjectPtr<AGlistRoomDoor> Door;
    UPROPERTY() TObjectPtr<AGlistCharacter> Character;
    UPROPERTY() TObjectPtr<APlayerController> PC;
    UPROPERTY() TObjectPtr<ACharacter> Blocker;
    FTransform InitialFrame;
    float Total=0,PhaseTime=0;
    int32 Phase=0;
    bool bFinished=false,bRelease=false,bNet=false,bSawIntermediate=false;
    void Aim();
    void PressE();
    void Next();
    void Finish(bool bPass,const TCHAR* Reason);
};
