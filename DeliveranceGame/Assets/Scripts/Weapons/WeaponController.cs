using UnityEngine;
using UnityEngine.InputSystem;
using System.Collections;

public class WeaponController : MonoBehaviour
{
    public GameObject axe;
    public bool CanAttack = true;
    public float attackCooldown = 1.0f;
    public bool isAttacking = false;

    void Update()
    {
        if (Mouse.current.leftButton.wasPressedThisFrame)
        {
            SwordAttack();
        }
    }

    public void SwordAttack()
    {
        isAttacking = true;
        CanAttack= false;
        Animator anim = axe.GetComponent<Animator>();
        anim.SetTrigger("Attack");
        //AudioSource ac = GetComponent<AudioSource>();
        //ac.PlayOneShot(AxeAttackSound);

        StartCoroutine(ResetAttackCooldown());

    }

    IEnumerator ResetAttackCooldown()
    {
        StartCoroutine(ResetAttackBool());
        yield return new WaitForSeconds(attackCooldown);
        CanAttack = true;
    }

    IEnumerator ResetAttackBool()
    {
        yield return new WaitForSeconds(1.0f);
        isAttacking= false;
    }
}