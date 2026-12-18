#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "PerimeterNightLighting.generated.h"
class ADayNightCycleManager;
class AStaticMeshActor;
class USpotLightComponent;
class UStaticMeshComponent;
class UMaterialInterface;
class UMaterialInstanceDynamic;

/** Local presentation of the replicated day/night clock; no extra network traffic or per-lamp ticks. */
UCLASS(Blueprintable)
class GLISTPRISON_API APerimeterNightLighting : public AActor
{
    GENERATED_BODY()
public:
    APerimeterNightLighting();
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;
    UPROPERTY(EditInstanceOnly,BlueprintReadOnly,Category="Perimeter") TSoftObjectPtr<ADayNightCycleManager> CycleManager;
    UPROPERTY(EditInstanceOnly,BlueprintReadOnly,Category="Perimeter") TArray<TSoftObjectPtr<AStaticMeshActor>> Fixtures;
    UPROPERTY(EditAnywhere,BlueprintReadOnly,Category="Perimeter") TObjectPtr<UMaterialInterface> LensMaterial;
    UPROPERTY(EditAnywhere,BlueprintReadOnly,Category="Perimeter") FVector LightLocalPosition=FVector(9.,0.,86.5);
    UPROPERTY(EditAnywhere,BlueprintReadOnly,Category="Perimeter",meta=(ClampMin="0")) float NightLumens=3000.f;
    UPROPERTY(EditAnywhere,BlueprintReadOnly,Category="Perimeter",meta=(ClampMin="1000",ClampMax="10000")) float TemperatureKelvin=4200.f;
    UPROPERTY(EditAnywhere,BlueprintReadOnly,Category="Perimeter",meta=(ClampMin="0")) float LensEmission=8.f;
    UPROPERTY(EditAnywhere,BlueprintReadOnly,Category="Perimeter",meta=(ClampMin="100")) float AttenuationRadius=1500.f;
    UPROPERTY(EditAnywhere,BlueprintReadOnly,Category="Perimeter",meta=(ClampMin="1",ClampMax="80")) float OuterConeDegrees=55.f;
    UPROPERTY(EditAnywhere,BlueprintReadOnly,Category="Perimeter",meta=(ClampMin="0",ClampMax="1")) float SwitchOnNightWeight=.2f;
    UPROPERTY(EditAnywhere,BlueprintReadOnly,Category="Perimeter",meta=(ClampMin="0",ClampMax="1")) float FullBrightnessNightWeight=.75f;
    UPROPERTY(EditAnywhere,BlueprintReadOnly,Category="Performance") bool bCastShadows=false;
    UPROPERTY(EditAnywhere,BlueprintReadOnly,Category="Performance",meta=(ClampMin="100")) float LightDrawDistance=6000.f;
    UFUNCTION(BlueprintPure,Category="Perimeter") float GetIlluminationAlpha() const { return AppliedAlpha; }
    UFUNCTION(BlueprintPure,Category="Perimeter") int32 GetActiveLampCount() const;
private:
    void Refresh();
    UPROPERTY(Transient) TArray<TObjectPtr<USpotLightComponent>> Lights;
    UPROPERTY(Transient) TArray<TObjectPtr<UMaterialInstanceDynamic>> LensInstances;
    UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Meshes;
    UPROPERTY(Transient) TArray<TObjectPtr<UMaterialInterface>> OriginalMaterials;
    float AppliedAlpha=-1.f;
};
