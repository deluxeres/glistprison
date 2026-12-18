#include "GlistCharacter.h"
#include "GlistGameplaySettings.h"
#include "Camera/PlayerCameraManager.h"
#include "GlistMovementComponent.h"
#include "GlistAnimInstance.h"
#include "GlistCrouchTestProbe.h"
#include "GlistCellDoorControl.h"
#include "DayNightCycleManager.h"
#include "GlistRoomDoor.h"
#include "GlistCodeGate.h"
#include "EngineUtils.h"
#include "Camera/CameraComponent.h"
#include "GameFramework/SpringArmComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/InputComponent.h"
#include "Net/UnrealNetwork.h"
#include "Sound/SoundBase.h"
#include "Sound/SoundAttenuation.h"
#include "Kismet/GameplayStatics.h"
#include "UObject/ConstructorHelpers.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Animation/BlendSpace1D.h"
#include "Animation/AnimSingleNodeInstance.h"
#include "Engine/SkeletalMesh.h"
#include "InputCoreTypes.h"
#include "Materials/MaterialInterface.h"
#include "Engine/Texture2D.h"

AGlistCharacter::AGlistCharacter(const FObjectInitializer& Init)
    : Super(Init.SetDefaultSubobjectClass<UGlistMovementComponent>(CharacterMovementComponentName))
{
    PrimaryActorTick.bCanEverTick = true;
    static ConstructorHelpers::FObjectFinder<UMaterialInterface> PauseMat(TEXT("/Game/Prison/UI/M_PauseReferenceGraphics"));
    static ConstructorHelpers::FObjectFinder<UTexture2D> PauseTex(TEXT("/Game/Prison/UI/T_PauseMenuReference"));
    PauseArtworkMaterial=PauseMat.Object;PauseArtworkTexture=PauseTex.Object;
    static ConstructorHelpers::FObjectFinder<UTexture2D> SettingsTex(TEXT("/Game/Prison/UI/T_SettingsMenuReference"));
    SettingsArtworkTexture=SettingsTex.Object;
    bReplicates = true;
    SetReplicateMovement(true);
    SetNetUpdateFrequency(45.f);
    SetMinNetUpdateFrequency(15.f);
    GetCapsuleComponent()->InitCapsuleSize(34.f,90.f);
    bUseControllerRotationYaw = false;
    bUseControllerRotationPitch = false;
    bUseControllerRotationRoll = false;
    BaseEyeHeight = 66.f;
    CrouchedEyeHeight=32.f;
    GetMesh()->SetRelativeLocation(FVector(0,0,-90));
    GetMesh()->SetRelativeRotation(FRotator(0,-90,0));
    GetMesh()->SetCollisionProfileName(TEXT("NoCollision"));
    GetMesh()->SetOwnerNoSee(true);
    GetMesh()->bCastHiddenShadow = true;
    GetMesh()->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
    FirstPersonCamera = CreateDefaultSubobject<UCameraComponent>(TEXT("FirstPersonCamera"));
    FirstPersonCamera->SetupAttachment(GetCapsuleComponent());
    FirstPersonCamera->SetRelativeLocation(FVector(0,0,66));
    FirstPersonCamera->bUsePawnControlRotation = true;
    FirstPersonCamera->FieldOfView = 90.f;
    ThirdPersonBoom = CreateDefaultSubobject<USpringArmComponent>(TEXT("ThirdPersonBoom"));
    ThirdPersonBoom->SetupAttachment(GetCapsuleComponent());
    ThirdPersonBoom->SetRelativeLocation(FVector(0,0,55));
    ThirdPersonBoom->TargetArmLength = 300.f;
    ThirdPersonBoom->bUsePawnControlRotation = true;
    ThirdPersonBoom->bDoCollisionTest = true;
    ThirdPersonBoom->ProbeSize = 12.f;
    ThirdPersonCamera = CreateDefaultSubobject<UCameraComponent>(TEXT("ThirdPersonCamera"));
    ThirdPersonCamera->SetupAttachment(ThirdPersonBoom, USpringArmComponent::SocketName);
    ThirdPersonCamera->bUsePawnControlRotation = false;
    ThirdPersonCamera->bAutoActivate = false;
    ThirdPersonCamera->FieldOfView = 85.f;
    for(int32 I=1;I<=4;++I)
    {
        const FString WalkPath=FString::Printf(TEXT("/Game/Prison/Audio/Footsteps/S_Footstep_SoftWalk_%02d"),I);
        const FString RunPath=FString::Printf(TEXT("/Game/Prison/Audio/Footsteps/S_Footstep_SoftRun_%02d"),I);
        ConstructorHelpers::FObjectFinder<USoundBase> Walk(*WalkPath),Run(*RunPath);
        if(Walk.Succeeded())WalkFootsteps.Add(Walk.Object);
        if(Run.Succeeded())RunFootsteps.Add(Run.Object);
    }
    FootstepAttenuation=CreateDefaultSubobject<USoundAttenuation>(TEXT("FootstepAttenuation"));
    auto& Attenuation=FootstepAttenuation->Attenuation;
    Attenuation.bAttenuate=true;
    Attenuation.bSpatialize=true;
    Attenuation.AttenuationShapeExtents=FVector(90.f);
    Attenuation.FalloffDistance=650.f;
    Attenuation.bEnableOcclusion=true;
    Attenuation.OcclusionVolumeAttenuation=.25f;
    Attenuation.OcclusionLowPassFilterFrequency=1200.f;
    static ConstructorHelpers::FObjectFinder<USkeletalMesh> Dora(TEXT("/Game/Prison/Characters/DoraPlayable/LocomotionV2/Source/Dora_Motions"));
    DoraMesh=Dora.Object;
    DoraLocomotionAsset=FSoftObjectPath(TEXT("/Game/Prison/Characters/DoraPlayable/LocomotionAligned/BS_Dora_Locomotion.BS_Dora_Locomotion"));
}
void AGlistCharacter::BeginPlay()
{
    Super::BeginPlay();
    CastChecked<UGlistMovementComponent>(GetCharacterMovement())->SettleInitialFloor();
    StandingCameraZ=FirstPersonCamera->GetRelativeLocation().Z;StandingBoomZ=ThirdPersonBoom->GetRelativeLocation().Z;
    if(!DoraLocomotion)DoraLocomotion=DoraLocomotionAsset.LoadSynchronous();
    bFirstPerson = true;
    FirstPersonCamera->SetActive(true);
    ThirdPersonCamera->SetActive(false);
    GetMesh()->SetOwnerNoSee(true);
    TurnTarget = GetActorRotation().Yaw;
    PreviousFootstepLocation=GetActorLocation();
    OriginalCharacterMesh=GetMesh()->GetSkeletalMeshAsset();
    OriginalCharacterAnimClass=GetMesh()->GetAnimClass();
    OriginalCharacterTransform=GetMesh()->GetRelativeTransform();
    for(auto* Material:GetMesh()->GetMaterials())OriginalCharacterMaterials.Add(Material);
    bAppearanceReady=true;
    if(CharacterVariant!=0)OnRep_CharacterVariant();
    ApplyLocalGameplaySettings();
    GetMesh()->TickAnimation(1.f/60.f,false);GetMesh()->RefreshBoneTransforms();
#if !UE_BUILD_SHIPPING
    if(FParse::Param(FCommandLine::Get(),TEXT("GlistSpawnOnly")))GetWorld()->SpawnActor<AGlistCrouchTestProbe>();
#endif
}
void AGlistCharacter::CrouchPressed(){if(!IsPauseMenuOpen()&&!IsGateKeypadOpen()){RequestSprint(false);Crouch();}}
void AGlistCharacter::CrouchReleased(){UnCrouch();}
void AGlistCharacter::OnStartCrouch(float Adjust,float Scaled)
{
    Super::OnStartCrouch(Adjust,Scaled);
    if(FirstPersonCamera)FirstPersonCamera->AddRelativeLocation(FVector(0,0,Adjust));
    if(ThirdPersonBoom)ThirdPersonBoom->AddRelativeLocation(FVector(0,0,Adjust));
}
void AGlistCharacter::OnEndCrouch(float Adjust,float Scaled)
{
    Super::OnEndCrouch(Adjust,Scaled);
    if(FirstPersonCamera)FirstPersonCamera->AddRelativeLocation(FVector(0,0,-Adjust));
    if(ThirdPersonBoom)ThirdPersonBoom->AddRelativeLocation(FVector(0,0,-Adjust));
}
void AGlistCharacter::PawnClientRestart()
{
    Super::PawnClientRestart();ApplyLocalGameplaySettings();
}
void AGlistCharacter::ApplyLocalGameplaySettings()
{
    if(!IsLocallyControlled())return;
    const auto* Settings=UGlistGameplaySettings::Get();
    FirstPersonCamera->SetFieldOfView(Settings->FieldOfView);
    ThirdPersonCamera->SetFieldOfView(Settings->FieldOfView);
    UGameplayStatics::SetSubtitlesEnabled(Settings->bSubtitles);
    if(!Settings->bCameraShake)if(auto* PC=Cast<APlayerController>(Controller))
        if(PC->PlayerCameraManager)PC->PlayerCameraManager->StopAllCameraShakes(true);
}
void AGlistCharacter::SetupPlayerInputComponent(UInputComponent* Input)
{
    Super::SetupPlayerInputComponent(Input);
    Input->BindAxis(TEXT("GlistForward"),this,&AGlistCharacter::MoveForward);
    Input->BindAxis(TEXT("GlistRight"),this,&AGlistCharacter::MoveRight);
    Input->BindAxis(TEXT("GlistYaw"),this,&AGlistCharacter::LookYaw);
    Input->BindAxis(TEXT("GlistPitch"),this,&AGlistCharacter::LookPitch);
    Input->BindAction(TEXT("GlistSprint"),IE_Pressed,this,&AGlistCharacter::SprintPressed);
    Input->BindAction(TEXT("GlistSprint"),IE_Released,this,&AGlistCharacter::SprintReleased);
    Input->BindAction(TEXT("GlistView"),IE_Pressed,this,&AGlistCharacter::ToggleView);
    Input->BindAction(TEXT("GlistPause"),IE_Pressed,this,&AGlistCharacter::TogglePauseMenu);
    Input->BindAction(TEXT("GlistInteract"),IE_Pressed,this,&AGlistCharacter::Interact);
    Input->BindAction(TEXT("GlistJump"),IE_Pressed,this,&ACharacter::Jump);
    Input->BindAction(TEXT("GlistJump"),IE_Released,this,&ACharacter::StopJumping);
    Input->BindAction(TEXT("GlistCrouch"),IE_Pressed,this,&AGlistCharacter::CrouchPressed);
    Input->BindAction(TEXT("GlistCrouch"),IE_Released,this,&AGlistCharacter::CrouchReleased);
    Input->BindKey(EKeys::One,IE_Pressed,this,&AGlistCharacter::SelectOriginalCharacter);
    Input->BindKey(EKeys::Two,IE_Pressed,this,&AGlistCharacter::SelectDoraCharacter);
    Input->BindKey(EKeys::NumPadOne,IE_Pressed,this,&AGlistCharacter::SelectOriginalCharacter);
    Input->BindKey(EKeys::NumPadTwo,IE_Pressed,this,&AGlistCharacter::SelectDoraCharacter);
}
void AGlistCharacter::SelectCharacter(uint8 Variant)
{
    if(Variant>1||IsGateKeypadOpen()||!IsLocallyControlled())return;
    ServerSelectCharacter(Variant);
}
void AGlistCharacter::ServerSelectCharacter_Implementation(uint8 Variant)
{
    if(Variant>1||Variant==CharacterVariant)return;
    if(Variant==1&&(!DoraMesh||!DoraLocomotion))return;
    CharacterVariant=Variant;OnRep_CharacterVariant();ForceNetUpdate();
}
void AGlistCharacter::OnRep_CharacterVariant()
{
    if(!bAppearanceReady||!OriginalCharacterMesh)return;
    if(CharacterVariant==1&&(!DoraMesh||!DoraLocomotion))return;
    auto* BodyMesh=GetMesh();
    BodyMesh->EmptyOverrideMaterials();
    if(CharacterVariant==1)
    {
        BodyMesh->SetSkeletalMesh(DoraMesh);
        const auto Bounds=DoraMesh->GetBounds();
        const float Height=Bounds.BoxExtent.Z*2.f;
        const float Scale=(GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight()*2.f-6.f)/FMath::Max(Height,1.f);
        BodyMesh->SetRelativeRotation(FRotator(0,OriginalCharacterTransform.Rotator().Yaw,0));
        BodyMesh->SetRelativeScale3D(FVector(Scale));
        DoraMeshBaseZ=-GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight()-(Bounds.Origin.Z-Bounds.BoxExtent.Z)*Scale;
        BodyMesh->SetRelativeLocation(FVector(0,0,DoraMeshBaseZ));
        BodyMesh->PlayAnimation(DoraLocomotion,true);
    }
    else
    {
        BodyMesh->SetSkeletalMesh(OriginalCharacterMesh);
        BodyMesh->SetRelativeTransform(OriginalCharacterTransform);
        for(int32 I=0;I<OriginalCharacterMaterials.Num();++I)BodyMesh->SetMaterial(I,OriginalCharacterMaterials[I]);
        BodyMesh->SetAnimationMode(EAnimationMode::AnimationBlueprint);
        BodyMesh->SetAnimInstanceClass(OriginalCharacterAnimClass);
    }
    BodyMesh->SetOwnerNoSee(bFirstPerson);
}
void AGlistCharacter::MoveForward(float Value)
{
    if (Controller && !FMath::IsNearlyZero(Value)) AddMovementInput(FRotationMatrix(FRotator(0,Controller->GetControlRotation().Yaw,0)).GetUnitAxis(EAxis::X),Value);
}
void AGlistCharacter::MoveRight(float Value)
{
    if (Controller && !FMath::IsNearlyZero(Value)) AddMovementInput(FRotationMatrix(FRotator(0,Controller->GetControlRotation().Yaw,0)).GetUnitAxis(EAxis::Y),Value);
}
void AGlistCharacter::LookYaw(float Value) { AddControllerYawInput(Value*.6f); }
void AGlistCharacter::LookPitch(float Value) { AddControllerPitchInput(Value*.6f); }
void AGlistCharacter::RequestSprint(bool bSprint) { CastChecked<UGlistMovementComponent>(GetCharacterMovement())->bSprintRequested = bSprint; }
void AGlistCharacter::SprintPressed() { RequestSprint(true); }
void AGlistCharacter::SprintReleased() { RequestSprint(false); }
void AGlistCharacter::Interact()
{
    if(!IsLocallyControlled()) return;
    if(IsGateKeypadOpen()||IsPauseMenuOpen())return;
    for(TActorIterator<AGlistCodeGate> It(GetWorld());It;++It)
        if(It->CanUse(this,true)){OpenGateKeypad(*It);return;}
    AActor* Best=nullptr; float Distance=MAX_flt;
    for(TActorIterator<AGlistCellDoorControl> It(GetWorld());It;++It)
    {
        const float D=FVector::DistSquared(GetActorLocation(),It->GetInteractionLocation());
        if(D<Distance&&It->CanInteract(this)) { Best=*It; Distance=D; }
    }
    for(TActorIterator<AGlistRoomDoor> It(GetWorld());It;++It)
    {
        const float D=FVector::DistSquared(GetActorLocation(),It->GetInteractionLocation());
        if(D<Distance&&It->CanInteract(this)) { Best=*It; Distance=D; }
    }
    if(Best) ServerInteract(Best,Controller?Controller->GetControlRotation():GetActorRotation());
}
void AGlistCharacter::ServerInteract_Implementation(AActor* Target,FRotator InteractionView)
{
    if(!IsValid(Target)||Target->GetWorld()!=GetWorld()||InteractionView.ContainsNaN())return;
    if(auto* Control=Cast<AGlistCellDoorControl>(Target))Control->TryToggle(this);
    else if(auto* Door=Cast<AGlistRoomDoor>(Target))Door->TryToggle(this,&InteractionView);
}
void AGlistCharacter::ToggleView()
{
    if (!IsLocallyControlled()) return;
    bFirstPerson = !bFirstPerson;
    FirstPersonCamera->SetActive(bFirstPerson);
    ThirdPersonCamera->SetActive(!bFirstPerson);
    GetMesh()->SetOwnerNoSee(bFirstPerson);
}
FRotator AGlistCharacter::GetLookRotation() const
{
    // Keep orbit look independent from character aim until head tracking is requested.
    if (!bFirstPerson) return GetActorRotation();
    return IsLocallyControlled() && Controller ? Controller->GetControlRotation() : ReplicatedLookRotation;
}
void AGlistCharacter::UpdateBodyFacing(float Dt)
{
    if (GetLocalRole() == ROLE_SimulatedProxy || Dt <= 0.f) return;
    const FRotator Look=Controller ? Controller->GetControlRotation() : ReplicatedLookRotation;
    const float Yaw = GetActorRotation().Yaw;
    const float Delta = FMath::FindDeltaAngleDegrees(Yaw,Look.Yaw);
    const bool bMoving = GetVelocity().SizeSquared2D() > 25.f || !GetCharacterMovement()->GetCurrentAcceleration().IsNearlyZero();
    const bool bOrbitFacing = IsLocallyControlled() && !bClientUpdating
        ? !bFirstPerson : CastChecked<UGlistMovementComponent>(GetCharacterMovement())->bThirdPersonFacing;
    if (bOrbitFacing)
    {
        bBodyTurning = false;
        TurnDirection = 0.f;
        // Face real momentum while moving; looking at the new input immediately makes reversals skate sideways.
        const FVector Intent = GetVelocity().SizeSquared2D()>FMath::Square(60.f)
            ? GetVelocity() : GetCharacterMovement()->GetCurrentAcceleration();
        if (bMoving && !Intent.IsNearlyZero())
            SetActorRotation(FRotator(0,FMath::FixedTurn(Yaw,Intent.Rotation().Yaw,Dt*420.f),0));
        TurnTarget = GetActorRotation().Yaw;
        return;
    }
    float NewYaw = Yaw;
    if (bMoving)
    {
        bBodyTurning = false;
        NewYaw = FMath::RInterpTo(FRotator(0,Yaw,0),FRotator(0,Look.Yaw,0),Dt,10.f).Yaw;
    }
    else
    {
        if (!bBodyTurning && FMath::Abs(Delta) > TurnInPlaceThreshold)
        {
            bBodyTurning = true;
            TurnTarget = Look.Yaw;
            TurnDirection = FMath::Sign(Delta);
        }
        if (bBodyTurning)
        {
            NewYaw = FMath::FixedTurn(Yaw,TurnTarget,Dt*115.f);
            if (FMath::Abs(FMath::FindDeltaAngleDegrees(NewYaw,TurnTarget)) < 2.f) bBodyTurning = false;
        }
    }
    SetActorRotation(FRotator(0,NewYaw,0));
}
void AGlistCharacter::Tick(float Dt)
{
    Super::Tick(Dt);
    FVector Eye=FirstPersonCamera->GetRelativeLocation();Eye.Z=FMath::FInterpTo(Eye.Z,bIsCrouched?CrouchedEyeHeight:StandingCameraZ,Dt,12.f);FirstPersonCamera->SetRelativeLocation(Eye);
    FVector Boom=ThirdPersonBoom->GetRelativeLocation();Boom.Z=FMath::FInterpTo(Boom.Z,bIsCrouched?StandingBoomZ-20.f:StandingBoomZ,Dt,12.f);ThirdPersonBoom->SetRelativeLocation(Boom);
    UpdateDayNightDebugInput();
    UpdateFootsteps(Dt);
    if(CharacterVariant==1)
    {
        if(auto* Anim=GetMesh()->GetSingleNodeInstance())Anim->SetBlendSpacePosition(FVector(GetVelocity().Size2D(),0,0));
        const auto* Move=GetCharacterMovement();
        const float FloorGap=Move->IsMovingOnGround()&&Move->CurrentFloor.IsWalkableFloor()?FMath::Max(0.f,Move->CurrentFloor.GetDistanceToFloor()-.3f):0.f;
        FVector Relative=GetMesh()->GetRelativeLocation();
        Relative.Z=DoraMeshBaseZ-FloorGap;
        GetMesh()->SetRelativeLocation(Relative);
    }
    if (HasAuthority() && Controller)
    {
        ReplicatedLookRotation = Controller->GetControlRotation();
    }
}
void AGlistCharacter::UpdateDayNightDebugInput()
{
#if !UE_BUILD_SHIPPING
    if(!IsLocallyControlled())return;
    const auto* PC=Cast<APlayerController>(Controller);
    const bool bHeld=PC&&!IsPauseMenuOpen()&&!IsGateKeypadOpen()&&PC->IsInputKeyDown(EKeys::L);
    if(bHeld!=bDayNightDebugHeld){bDayNightDebugHeld=bHeld;ServerSetDayNightDebugAcceleration(bHeld);}
#endif
}
void AGlistCharacter::ServerSetDayNightDebugAcceleration_Implementation(bool bHeld)
{
#if !UE_BUILD_SHIPPING
    auto* PC=Cast<APlayerController>(Controller);
    for(TActorIterator<ADayNightCycleManager> It(GetWorld());It;++It){It->RequestDebugAcceleration(PC,bHeld);break;}
#endif
}
void AGlistCharacter::UpdateFootsteps(float Dt)
{
    const FVector Position=GetActorLocation();
    const float Distance=FVector::Dist2D(Position,PreviousFootstepLocation);
    PreviousFootstepLocation=Position;
    if(GetNetMode()==NM_DedicatedServer||Dt<=0)return;
    const auto* Move=GetCharacterMovement();
    const float Speed=GetVelocity().Size2D();
    // Measure real travel: pushing a wall, standing still and falling make no steps.
    // Ignore teleports/network corrections instead of emitting a burst of footsteps.
    if(!Move->IsMovingOnGround()||Speed<25.f||Distance<.01f||Distance>FMath::Max(100.f,Speed*Dt*3.f+30.f))
    {
        FootstepDistance=0;bFootstepMoving=false;bFootContact[0]=bFootContact[1]=true;return;
    }
    const auto* GlistMove=CastChecked<UGlistMovementComponent>(Move);
    const bool Running=!bIsCrouched&&Speed>(GlistMove->WalkSpeed+GlistMove->SprintSpeed)*.5f;
    const float Stride=Running?148.f:108.f;
    if(!bFootstepMoving){FootstepDistance=Stride*.45f;bFootstepMoving=true;}
    if(auto* Anim=Cast<UGlistAnimInstance>(GetMesh()->GetAnimInstance()))
    {
        bool Contact=false;
        const FName Curves[]={TEXT("FootPlant_L"),TEXT("FootPlant_R")};
        for(int32 I=0;I<2;++I)
        {
            const float Plant=Anim->GetCurveValue(Curves[I]);
            if(Plant<.25f)bFootContact[I]=false;
            else if(Plant>.7f&&!bFootContact[I]){bFootContact[I]=true;Contact=true;}
        }
        if(!Contact)return;
    }
    else
    {
        // The alternate Dora single-node character has no contact curves.
        FootstepDistance+=Distance;
        if(FootstepDistance<Stride)return;
        FootstepDistance=FMath::Fmod(FootstepDistance,Stride);
    }
    const auto& Sounds=Running?RunFootsteps:WalkFootsteps;
    if(Sounds.IsEmpty())return;
    int32& Last=Running?PreviousRunFootstep:PreviousWalkFootstep;
    int32 Index=FMath::RandRange(0,Sounds.Num()-1);
    if(Sounds.Num()>1&&Index==Last)Index=(Index+1+FMath::RandRange(0,Sounds.Num()-2))%Sounds.Num();
    Last=Index;
    const float Volume=FootstepVolume*(Running?1.12f:1.f)*FMath::FRandRange(.92f,1.f);
    const float Pitch=FMath::FRandRange(.975f,1.025f);
    if(IsLocallyControlled())UGameplayStatics::PlaySound2D(this,Sounds[Index],Volume,Pitch);
    else UGameplayStatics::PlaySoundAtLocation(this,Sounds[Index],Position-FVector(0,0,85),Volume,Pitch,0.f,FootstepAttenuation);
    if(FParse::Param(FCommandLine::Get(),TEXT("GlistFootstepTest")))
        UE_LOG(LogTemp,Display,TEXT("GLIST_FOOTSTEP mode=%s time=%.3f speed=%.1f variant=%d"),Running?TEXT("run"):TEXT("walk"),GetWorld()->GetTimeSeconds(),Speed,Index);
}
void AGlistCharacter::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME_CONDITION(AGlistCharacter, ReplicatedLookRotation, COND_SkipOwner);
    DOREPLIFETIME_CONDITION(AGlistCharacter, bFirstPerson, COND_SkipOwner);
    DOREPLIFETIME_CONDITION(AGlistCharacter, bBodyTurning, COND_SkipOwner);
    DOREPLIFETIME_CONDITION(AGlistCharacter, TurnDirection, COND_SkipOwner);
    DOREPLIFETIME(AGlistCharacter,CharacterVariant);
}
