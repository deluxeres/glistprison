#include "GlistCharacter.h"
#include "GlistMovementComponent.h"
#include "GlistCellDoorControl.h"
#include "GlistRoomDoor.h"
#include "GlistCodeGate.h"
#include "EngineUtils.h"
#include "Camera/CameraComponent.h"
#include "GameFramework/SpringArmComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/InputComponent.h"
#include "Net/UnrealNetwork.h"

AGlistCharacter::AGlistCharacter(const FObjectInitializer& Init)
    : Super(Init.SetDefaultSubobjectClass<UGlistMovementComponent>(CharacterMovementComponentName))
{
    PrimaryActorTick.bCanEverTick = true;
    bReplicates = true;
    SetReplicateMovement(true);
    SetNetUpdateFrequency(45.f);
    SetMinNetUpdateFrequency(15.f);
    GetCapsuleComponent()->InitCapsuleSize(34.f,90.f);
    bUseControllerRotationYaw = false;
    bUseControllerRotationPitch = false;
    bUseControllerRotationRoll = false;
    BaseEyeHeight = 66.f;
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
}
void AGlistCharacter::BeginPlay()
{
    Super::BeginPlay();
    bFirstPerson = true;
    FirstPersonCamera->SetActive(true);
    ThirdPersonCamera->SetActive(false);
    GetMesh()->SetOwnerNoSee(true);
    TurnTarget = GetActorRotation().Yaw;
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
    Input->BindAction(TEXT("GlistInteract"),IE_Pressed,this,&AGlistCharacter::Interact);
    Input->BindAction(TEXT("GlistJump"),IE_Pressed,this,&ACharacter::Jump);
    Input->BindAction(TEXT("GlistJump"),IE_Released,this,&ACharacter::StopJumping);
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
    if(IsGateKeypadOpen())return;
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
        const FVector Intent = GetCharacterMovement()->GetCurrentAcceleration().IsNearlyZero()
            ? GetVelocity() : GetCharacterMovement()->GetCurrentAcceleration();
        if (bMoving && !Intent.IsNearlyZero())
            SetActorRotation(FMath::RInterpTo(FRotator(0,Yaw,0),FRotator(0,Intent.Rotation().Yaw,0),Dt,10.f));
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
    if (HasAuthority() && Controller)
    {
        ReplicatedLookRotation = Controller->GetControlRotation();
    }
}
void AGlistCharacter::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME_CONDITION(AGlistCharacter, ReplicatedLookRotation, COND_SkipOwner);
    DOREPLIFETIME_CONDITION(AGlistCharacter, bFirstPerson, COND_SkipOwner);
    DOREPLIFETIME_CONDITION(AGlistCharacter, bBodyTurning, COND_SkipOwner);
    DOREPLIFETIME_CONDITION(AGlistCharacter, TurnDirection, COND_SkipOwner);
}
