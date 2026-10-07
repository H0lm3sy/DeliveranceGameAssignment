using System.Collections;
using System.Collections.Generic;
using UnityEngine;

public class Enemy : MonoBehaviour
{
    private float health = 3;

    GameObject player;
    //Animator animator;

    // Start is called once before the first execution of Update after the MonoBehaviour is created
    void Start()
    {

        player = GameObject.FindWithTag("Player");
        //animator = GetComponent<Animator>();        

    }

    public void TakeDamage(float damageAmount)
    {
        health -= damageAmount;
        //animator.SetTrigger("damage");

        if (health <= 0)
        {
            Die();
        }

    }

    void Die() 
    {
        Destroy(this.gameObject);
    }
}
