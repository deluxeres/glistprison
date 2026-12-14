#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GlistRoomDoor.h"
#include "GlistCodeGate.generated.h"
class ACharacter;
class UTexture2D;
class USoundBase;
UCLASS(Blueprintable)
class GLISTPRISON_API AGlistCodeGate : public AActor
{
 GENERATED_BODY()
public:
 AGlistCodeGate();
 virtual void BeginPlay() override;
 virtual void Tick(float Dt) override;
 virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& Out) const override;
 UPROPERTY(VisibleAnywhere) TObjectPtr<USceneComponent> GateRoot;
 UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Frame;
 UPROPERTY(VisibleAnywhere) TObjectPtr<USceneComponent> LeftHinge;
 UPROPERTY(VisibleAnywhere) TObjectPtr<USceneComponent> RightHinge;
 UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> LeftLeaf;
 UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> RightLeaf;
 UPROPERTY(EditInstanceOnly,Category="Code Gate") TObjectPtr<AActor> Keypad;
 UPROPERTY(EditDefaultsOnly,Category="Code Gate") TObjectPtr<UTexture2D> KeypadArtwork;
 UPROPERTY(EditDefaultsOnly,Category="Code Gate") TObjectPtr<USoundBase> KeypressSound;
 UPROPERTY(EditDefaultsOnly,Category="Code Gate") TObjectPtr<USoundBase> SuccessSound;
 UPROPERTY(EditAnywhere,Category="Code Gate") FString AccessCode=TEXT("0000");
 UPROPERTY(EditAnywhere,Category="Code Gate") float MotionSeconds=1.5f;
 UPROPERTY(EditAnywhere,Category="Code Gate") float SwingDegrees=95.f;
 bool CanUse(const ACharacter* User,bool bRequireAim) const;
 bool Submit(ACharacter* User,const FString& Code);
 bool IsOpen() const { return Motion.bOpen; }
 float GetOpenFraction() const;
private:
 UPROPERTY(ReplicatedUsing=OnRep_Motion) FRoomDoorMotion Motion;
 UFUNCTION() void OnRep_Motion();
 float Applied=0.f;
 FTimerHandle RetryTimer;
 TMap<TWeakObjectPtr<ACharacter>,double> LastAttempts;
 double Clock() const;
 void StartMotion(float Target);
 void Apply(float Fraction);
 void RetryOpening();
 float Clearance(float Fraction) const;
};
