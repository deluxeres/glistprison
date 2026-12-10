#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GlistRoomDoor.generated.h"
class UStaticMeshComponent;
class ACharacter;

USTRUCT()
struct FRoomDoorMotion
{
    GENERATED_BODY()
    UPROPERTY() float From=0.f;
    UPROPERTY() float To=0.f;
    UPROPERTY() double StartTime=0.;
    UPROPERTY() bool bOpen=false;
};

/** Fixed frame and a server-authoritative hinged leaf, interactable from both sides. */
UCLASS(Blueprintable)
class GLISTPRISON_API AGlistRoomDoor : public AActor
{
    GENERATED_BODY()
public:
    AGlistRoomDoor();
    virtual void BeginPlay() override;
    virtual void Tick(float Dt) override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& Out) const override;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly) TObjectPtr<USceneComponent> DoorRoot;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly) TObjectPtr<UStaticMeshComponent> Frame;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly) TObjectPtr<USceneComponent> Hinge;
    UPROPERTY(VisibleAnywhere,BlueprintReadOnly) TObjectPtr<UStaticMeshComponent> Leaf;
    UPROPERTY(EditAnywhere,Category="Door",meta=(ClampMin=".2")) float OpenDuration=1.05f;
    UPROPERTY(EditAnywhere,Category="Door",meta=(ClampMin="30",ClampMax="120")) float SwingDegrees=95.f;
    UPROPERTY(EditAnywhere,Category="Door") float InteractionRange=240.f;
    bool CanInteract(const ACharacter* Character,const FRotator* ViewOverride=nullptr) const;
    bool TryToggle(ACharacter* Character,const FRotator* ViewOverride=nullptr);
    FVector GetInteractionLocation() const;
    float GetAngle() const;
    bool IsOpen() const { return Motion.bOpen; }
    bool IsMoving() const { return FMath::Abs(GetAngle()-Motion.To)>.1f; }
    bool WouldHitPawn(float Angle) const;
private:
    UPROPERTY(ReplicatedUsing=OnRep_Motion) FRoomDoorMotion Motion;
    UFUNCTION() void OnRep_Motion();
    float AppliedAngle=0.f;
    float LastOpenAngle=95.f;
    double LastUseTime=-100.;
    double ServerTime() const;
    void StartMotion(float Goal,bool bOpen);
    void ApplyAngle(float Angle);
    float PawnClearance(float Angle) const;
};
