#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GlistCellDoorControl.generated.h"
class UStaticMeshComponent;
class UPointLightComponent;
class UMaterialInterface;
class UMaterialInstanceDynamic;
class ACharacter;

UENUM(BlueprintType)
enum class ECellDoorPhase : uint8 { Closed, Opening, Open, Closing };

USTRUCT()
struct FCellDoorMotion
{
    GENERATED_BODY()
    UPROPERTY() ECellDoorPhase Phase=ECellDoorPhase::Closed;
    UPROPERTY() float From=0.f;
    UPROPERTY() float To=0.f;
    UPROPERTY() double StartTime=0.;
};

/** Replicated door command/state. Each peer evaluates the same movement locally. */
UCLASS(Blueprintable)
class GLISTPRISON_API AGlistCellDoorControl : public AActor
{
    GENERATED_BODY()
public:
    AGlistCellDoorControl();
    virtual void BeginPlay() override;
    virtual void Tick(float Dt) override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& Out) const override;
    UPROPERTY(EditInstanceOnly,BlueprintReadOnly,Category="Doors") TObjectPtr<AActor> Panel;
    UPROPERTY(EditAnywhere,Category="Doors",meta=(ClampMin=".2")) float OpenDuration=1.65f;
    UPROPERTY(EditAnywhere,Category="Doors") FVector Travel=FVector(0,-116,0);
    UPROPERTY(EditAnywhere,Category="Interaction",meta=(ClampMin="50")) float InteractionRange=240.f;
    UPROPERTY(EditAnywhere,Category="Indicators") TObjectPtr<UMaterialInterface> IndicatorMaterial;
    UPROPERTY(VisibleAnywhere) TObjectPtr<USceneComponent> ControlRoot;
    UPROPERTY(VisibleAnywhere) TObjectPtr<USceneComponent> InteractionPoint;
    UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> GreenLamp;
    UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> RedLamp;
    UPROPERTY(VisibleAnywhere) TObjectPtr<UPointLightComponent> GreenLight;
    UPROPERTY(VisibleAnywhere) TObjectPtr<UPointLightComponent> RedLight;
    bool CanInteract(const ACharacter* Character) const;
    bool TryToggle(ACharacter* Character);
    FVector GetInteractionLocation() const;
    float GetProgress() const;
    ECellDoorPhase GetPhase() const { return Motion.Phase; }
    bool IsGreenLit() const { return bGreenLit; }
    bool IsRedLit() const { return bRedLit; }
    bool IsPassageOccupied() const;
    int32 GetDoorPartCount() const { return Parts.Num(); }
    FBox GetFirstPassageBounds() const;
protected:
    UPROPERTY(ReplicatedUsing=OnRep_Motion) FCellDoorMotion Motion;
    UFUNCTION() void OnRep_Motion();
private:
    struct FPart { TWeakObjectPtr<AActor> Actor; FVector Closed; };
    TArray<FPart> Parts;
    TArray<FBox> Passages;
    TArray<TWeakObjectPtr<AActor>> HelpLabels,StatusLabels;
    UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> GreenMaterial;
    UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> RedMaterial;
    bool bGreenLit=false,bRedLit=false,bBlocked=false;
    ECellDoorPhase LastTextPhase=ECellDoorPhase::Closed;
    double ServerTime() const;
    void StartMotion(float Goal);
    void ApplyMotion();
    void UpdateIndicators();
    void UpdateText(bool Force=false);
};
