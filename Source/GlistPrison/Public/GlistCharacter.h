#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "GlistCharacter.generated.h"
class UCameraComponent;
class USpringArmComponent;
class AGlistCellDoorControl;
class AGlistCodeGate;
class AGlistPullUpBar;
class SWidget;
class USoundBase;
class UAudioComponent;
class USoundAttenuation;
class UBlendSpace1D;
class UMaterialInterface;
class UMaterialInstanceDynamic;
class UTexture2D;
class UStaticMesh;
class UStaticMeshComponent;
class UAnimSequence;
class AStaticMeshActor;

UCLASS(Blueprintable)
class GLISTPRISON_API AGlistCharacter : public ACharacter
{
    GENERATED_BODY()
public:
    AGlistCharacter(const FObjectInitializer& Init = FObjectInitializer::Get());
    virtual void Tick(float Dt) override;
    virtual void PawnClientRestart() override;
    virtual void OnStartCrouch(float HalfHeightAdjust,float ScaledHalfHeightAdjust) override;
    virtual void OnEndCrouch(float HalfHeightAdjust,float ScaledHalfHeightAdjust) override;
    void CrouchPressed();
    void CrouchReleased();
    void UpdateBodyFacing(float Dt);
    float GetBodyTurnTarget() const { return TurnTarget; }
    void RestoreBodyTurn(bool bTurning,float Target,float Direction) { bBodyTurning=bTurning; TurnTarget=Target; TurnDirection=Direction; }
    virtual void SetupPlayerInputComponent(UInputComponent* Input) override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& Out) const override;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) TObjectPtr<UCameraComponent> FirstPersonCamera;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) TObjectPtr<UCameraComponent> ThirdPersonCamera;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) TObjectPtr<USpringArmComponent> ThirdPersonBoom;
    UPROPERTY(BlueprintReadOnly, Replicated) FRotator ReplicatedLookRotation;
    UPROPERTY(BlueprintReadOnly, Replicated) bool bBodyTurning = false;
    UPROPERTY(BlueprintReadOnly, Replicated) float TurnDirection = 0.f;
    UPROPERTY(BlueprintReadOnly, Replicated) bool bFirstPerson = true;
    UPROPERTY(EditDefaultsOnly, Category="Glist|Camera") float TurnInPlaceThreshold = 65.f;
    UPROPERTY(EditDefaultsOnly, Category="Glist|Audio") TArray<TObjectPtr<USoundBase>> WalkFootsteps;
    UPROPERTY(EditDefaultsOnly, Category="Glist|Audio") TArray<TObjectPtr<USoundBase>> RunFootsteps;
    UPROPERTY(EditDefaultsOnly, Category="Glist|Audio",meta=(ClampMin="0",ClampMax="1")) float FootstepVolume = .34f;
    UPROPERTY(EditDefaultsOnly, Category="Glist|Characters") TObjectPtr<USkeletalMesh> DoraMesh;
    UPROPERTY(EditDefaultsOnly, Category="Glist|Characters") TObjectPtr<UBlendSpace1D> DoraLocomotion;
    UPROPERTY(EditDefaultsOnly, Category="Glist|Characters") TSoftObjectPtr<UBlendSpace1D> DoraLocomotionAsset;
    UPROPERTY(BlueprintReadOnly, ReplicatedUsing=OnRep_CharacterVariant, Category="Glist|Characters") uint8 CharacterVariant=0;
    UFUNCTION(BlueprintCallable) void SelectCharacter(uint8 Variant);
    UFUNCTION(Server,Reliable) void ServerSelectCharacter(uint8 Variant);
    UFUNCTION(BlueprintCallable) void ToggleView();
    UFUNCTION(BlueprintCallable) void RequestSprint(bool bSprint);
    UPROPERTY(BlueprintReadOnly, Replicated, Category="Glist|Stamina") float Stamina=100.f;
    UPROPERTY(EditDefaultsOnly, Category="Glist|Stamina",meta=(ClampMin="1")) float MaxStamina=100.f;
    UPROPERTY(EditDefaultsOnly, Category="Glist|Stamina",meta=(ClampMin="0")) float StaminaDrainPerSecond=12.5f;
    UPROPERTY(EditDefaultsOnly, Category="Glist|Stamina",meta=(ClampMin="0")) float StaminaRestorePerSecond=20.f;
    UPROPERTY(BlueprintReadOnly, Replicated, Category="Glist|Stamina") bool bStaminaExhausted=false;
    UFUNCTION(BlueprintPure) bool CanSprint() const { return !bStaminaExhausted&&Stamina>0.f; }
    UFUNCTION(BlueprintPure) float GetStaminaRatio() const { return FMath::Clamp(Stamina/FMath::Max(1.f,MaxStamina),0.f,1.f); }
    UFUNCTION(BlueprintPure) FRotator GetLookRotation() const;
    UFUNCTION(BlueprintCallable) void MoveForward(float Value);
    UFUNCTION(BlueprintCallable) void MoveRight(float Value);
    UFUNCTION(BlueprintCallable) void Interact();
    UFUNCTION(Server,Reliable) void ServerInteract(AActor* Target,FRotator InteractionView);
    AGlistPullUpBar* FindPullUpBar() const;
    AGlistPullUpBar* GetPullUpBar() const { return PullUpBar; }
    bool IsSleeping() const { return SleepingBed != nullptr; }
    AStaticMeshActor* FindSleepingBed(double* OutDistanceSquared = nullptr) const;
    float GetInteractionReach() const;
    FVector GetInteractionTarget() const { return InteractionTarget; }
    float GetPullUpKeyPulse() const { return PullUpKeyPulse; }
    void MountPullUpBar(AGlistPullUpBar& Bar, const FVector& Position, const FRotator& Facing);
    void ReleasePullUpBar();
    UFUNCTION(Server,Reliable) void ServerSetDayNightDebugAcceleration(bool bHeld);
    void OpenGateKeypad(AGlistCodeGate* Gate);
    void CloseGateKeypad();
    void SubmitGateCode(AGlistCodeGate* Gate,const FString& Code);
    bool IsGateKeypadOpen() const { return GateKeypadWidget.IsValid(); }
    void TogglePauseMenu();
    void ClosePauseMenu();
    void ApplyLocalGameplaySettings();
    bool IsPauseMenuOpen() const { return PauseMenuWidget.IsValid(); }
    UFUNCTION(Server,Reliable) void ServerSubmitGateCode(AGlistCodeGate* Gate,const FString& Code);
    UFUNCTION(Client,Reliable) void ClientGateCodeResult(AGlistCodeGate* Gate,bool bSuccess);
protected:
    virtual void BeginPlay() override;
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;
    void UpdateDayNightDebugInput();
    bool bDayNightDebugHeld=false;
    void SprintPressed();
    void SprintReleased();
    void LookYaw(float Value);
    void LookPitch(float Value);
    void JumpOrPullUp();
    void UpdatePullUpInput(float DeltaSeconds);
    UFUNCTION() void OnRep_PullUpBar();
    UFUNCTION(Server, Reliable) void ServerSetPullUpGrip(bool bHeld);
    UFUNCTION(Server, Reliable) void ServerTapPullUp();
    UPROPERTY(Replicated)
    FVector_NetQuantize PullUpMountPosition;
    UPROPERTY(ReplicatedUsing=OnRep_PullUpBar)
    TObjectPtr<AGlistPullUpBar> PullUpBar;
    float PullUpKeyPulse = 0.f;
    bool bPullUpGripSent = false;
    bool bRestoreFirstPersonAfterPullUp = false;
    bool bPullUpCameraActive = false;
    float TurnTarget = 0.f;
    float StandingCameraZ=66.f,StandingBoomZ=55.f;
    TSharedPtr<SWidget> GateKeypadWidget;
    TWeakObjectPtr<AGlistCodeGate> ActiveCodeGate;
    FTimerHandle GateUICloseTimer;
    void UpdateFootsteps(float Dt);
    void UpdateStamina(float Dt);
    UPROPERTY() TObjectPtr<USoundAttenuation> FootstepAttenuation;
    FVector PreviousFootstepLocation = FVector::ZeroVector;
    float FootstepDistance = 0.f;
    bool bFootstepMoving = false;
    bool bWaterStanding = false;
    bool bFootContact[2]={true,true};
    int32 PreviousWalkFootstep = INDEX_NONE, PreviousRunFootstep = INDEX_NONE;
    void SelectOriginalCharacter(){SelectCharacter(0);}
    void SelectDoraCharacter(){SelectCharacter(1);}
    UFUNCTION() void OnRep_CharacterVariant();
    UPROPERTY(Transient) TObjectPtr<USkeletalMesh> OriginalCharacterMesh;
    UPROPERTY(Transient) TSubclassOf<UAnimInstance> OriginalCharacterAnimClass;
    UPROPERTY() TObjectPtr<USkeletalMesh> ReplacementFemaleMesh;
    UPROPERTY() TSoftClassPtr<UAnimInstance> ReplacementFemaleAnimClassAsset;
    UPROPERTY(Transient) TSubclassOf<UAnimInstance> ReplacementFemaleAnimClass;
    UPROPERTY(Transient) TArray<TObjectPtr<UMaterialInterface>> OriginalCharacterMaterials;
    FTransform OriginalCharacterTransform;
    bool bAppearanceReady=false;
    void CreateFirstPersonInteractionHand();
    void RefreshFirstPersonInteractionHand();
    void UpdateInteractionGesture(float DeltaSeconds);
    void PlayInteractionGesture(const FVector& Target);
    UFUNCTION(NetMulticast, Unreliable) void MulticastInteractionGesture(FVector_NetQuantize Target);
    UPROPERTY() TObjectPtr<UStaticMeshComponent> FirstPersonInteractionHand;
    UPROPERTY() TObjectPtr<UStaticMesh> InmateInteractionHandMesh;
    UPROPERTY() TObjectPtr<UStaticMesh> MischiefInteractionHandMesh;
    FVector InteractionTarget = FVector::ZeroVector;
    float InteractionGestureTime = 1.f;
    void LoadSleepAnimations();
    bool CanUseBed(const AStaticMeshActor& Bed, double& DistanceSquared) const;
    void LieOnBed(AStaticMeshActor& Bed);
    void LeaveBed();
    UFUNCTION() void OnRep_SleepingBed();
    UPROPERTY(ReplicatedUsing=OnRep_SleepingBed) TObjectPtr<AStaticMeshActor> SleepingBed;
    UPROPERTY() TArray<TSoftObjectPtr<UAnimSequence>> SleepAnimationAssets;
    UPROPERTY(Transient) TArray<TObjectPtr<UAnimSequence>> SleepAnimations;
    UPROPERTY(Transient) TSubclassOf<UAnimInstance> WakeAnimClass;
    FTransform WakeMeshTransform;
    FVector WakePosition = FVector::ZeroVector;
    FRotator WakeFacing = FRotator::ZeroRotator;
    FRotator WakeView = FRotator::ZeroRotator;
    ECollisionEnabled::Type WakeCollision = ECollisionEnabled::QueryAndPhysics;
    float WakeCameraDistance = 300.f;
    bool bWakeCameraCollision = true;
    bool bSleepPoseActive = false;
    bool bWakeFirstPerson = true;
    float DoraMeshBaseZ=0.f;
    TSharedPtr<SWidget> PauseMenuWidget;
    UPROPERTY(EditDefaultsOnly, Category="Glist|Pause Menu Audio")
    TObjectPtr<USoundBase> PauseMenuMusic;

    UPROPERTY(EditDefaultsOnly, Category="Glist|Pause Menu Audio", meta=(ClampMin="0", ClampMax="1"))
    float PauseMenuMusicVolume = 1.0f;

    UPROPERTY(EditDefaultsOnly, Category="Glist|Pause Menu Audio", meta=(ClampMin="0"))
    float PauseMenuMusicFadeIn = 1.0f;

    UPROPERTY(EditDefaultsOnly, Category="Glist|Pause Menu Audio", meta=(ClampMin="0"))
    float PauseMenuMusicFadeOut = 1.0f;

    UPROPERTY(Transient)
    TObjectPtr<UAudioComponent> PauseMenuAudioComponent;
    UPROPERTY() TObjectPtr<UMaterialInterface> PauseArtworkMaterial;
    UPROPERTY() TObjectPtr<UTexture2D> PauseArtworkTexture;
    UPROPERTY() TObjectPtr<UTexture2D> SettingsArtworkTexture;
    UPROPERTY(Transient) TArray<TObjectPtr<UMaterialInstanceDynamic>> PauseArtworkMIDs;
};
