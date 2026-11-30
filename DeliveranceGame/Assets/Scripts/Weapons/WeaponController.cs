using UnityEngine;
using UnityEngine.InputSystem;
using System.Collections;

public class WeaponController : MonoBehaviour
{
    private GameObject axe;
    private Collider weaponCollider;
    private Animator anim;

    public bool CanAttack = true;
    public float attackCooldown = 1.0f;
    public bool isAttacking = false;

    public AudioSource audioSource;   // assign the Player's (or gunContainer's) AudioSource
    private AudioClip slash;          // set automatically when a weapon is equipped

    private void Update()
    {
        // Nothing equipped yet, so nothing to swing
        if (anim == null || Mouse.current == null) return;

        if (Mouse.current.leftButton.wasPressedThisFrame && CanAttack)
        {
            SwordAttack();
        }
    }

    // Called by PickUpController when a weapon is picked up
    public void Equip(GameObject weapon)
    {
        axe = weapon;
        weaponCollider = axe.GetComponentInChildren<Collider>();
        anim = axe.GetComponentInChildren<Animator>();

        PickUpController ws = axe.GetComponentInChildren<PickUpController>();
        slash = ws != null ? ws.swingClip : null;

        CanAttack = true;
        isAttacking = false;

        if (weaponCollider != null) weaponCollider.enabled = false;
        if (anim != null) anim.enabled = true;   // after the held pose is set

        // Show "Press Q to drop weapon"
        if (PromptUI.Instance != null) PromptUI.Instance.SetHoldingWeapon(true);
    }

    public void Unequip()
    {
        StopAllCoroutines();
        isAttacking = false;
        CanAttack = true;

        slash = null;

        if (weaponCollider != null) weaponCollider.enabled = true;
        if (anim != null) anim.enabled = false;  // let physics take over

        axe = null;
        anim = null;
        weaponCollider = null;

        // Hide the drop prompt
        if (PromptUI.Instance != null) PromptUI.Instance.SetHoldingWeapon(false);
    }

    public void SwordAttack()
    {
        isAttacking = true;
        CanAttack = false;

        anim.SetTrigger("Attack");
        if (audioSource != null && slash != null)
        {
            audioSource.PlayOneShot(slash);
        }

        EnableWeaponCollider();

        StartCoroutine(ResetAttackCooldown());
    }

    public void EnableWeaponCollider()
    {
        if (weaponCollider != null) weaponCollider.enabled = true;
    }

    public void DisableWeaponCollider()
    {
        if (weaponCollider != null) weaponCollider.enabled = false;
    }

    private IEnumerator ResetAttackCooldown()
    {
        StartCoroutine(ResetAttackBool());

        yield return new WaitForSeconds(attackCooldown);
        CanAttack = true;
        DisableWeaponCollider();
    }

    private IEnumerator ResetAttackBool()
    {
        yield return new WaitForSeconds(1.0f);
        isAttacking = false;
    }
}