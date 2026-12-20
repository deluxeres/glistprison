#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GlistLaundryWater.generated.h"

class UInstancedStaticMeshComponent;
class UStaticMeshComponent;
class UMaterialInstanceDynamic;
class ACharacter;

/** One manually placed puddle. Transform, size and shape are shared by rendering and foot contacts. */
UCLASS(Blueprintable, meta=(DisplayName="Editable Puddle"))
class GLISTPRISON_API AGlistLaundryWater : public AActor
{
    GENERATED_BODY()
public:
    AGlistLaundryWater();
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;
    UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Puddle;
    UPROPERTY(VisibleAnywhere) TObjectPtr<UInstancedStaticMeshComponent> Droplets;
    UPROPERTY(EditAnywhere, Category="Puddle|Shape", meta=(ClampMin="10", UIMin="10", Units="cm")) FVector2D HalfExtent=FVector2D(110,70);
    UPROPERTY(EditAnywhere, Category="Puddle|Shape", meta=(ClampMin="0", ClampMax="9999")) int32 ShapeSeed=1;
    UPROPERTY(EditAnywhere, Category="Puddle|Shape", meta=(ClampMin="0", ClampMax="0.35")) float EdgeVariation=.14f;
    UPROPERTY(EditAnywhere, Category="Puddle|Appearance", meta=(ClampMin="0.04", ClampMax="0.35")) float SurfaceRoughness=.11f;
    UPROPERTY(EditAnywhere, Category="Puddle|Appearance", meta=(ClampMin="0.05", ClampMax="2")) float OpticalDepth=.6f;
    float WetnessAt(const FVector& Position) const;
    bool AddFootstep(const FVector& Position, bool bRunning);
    static void ReactToFootstep(ACharacter* Character, bool bRunning, int32 Foot);
    virtual void OnConstruction(const FTransform& Transform) override;
    virtual void PostRegisterAllComponents() override;
#if WITH_EDITOR
    virtual void PostEditMove(bool bFinished) override;
    virtual void PostEditChangeProperty(FPropertyChangedEvent& Event) override;
#endif
private:
    struct FDrop { FVector Origin,Velocity; float Born=-100.f; };
    TArray<FDrop> Drops;
    UPROPERTY(Transient, DuplicateTransient) TObjectPtr<UMaterialInstanceDynamic> PuddleSurface;
    int32 NextRipple=0,NextDrop=0;
};
