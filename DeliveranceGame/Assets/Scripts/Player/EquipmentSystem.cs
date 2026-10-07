using System.Collections;
using System.Collections.Generic;
using UnityEngine;

public class EquipmentSystem : MonoBehaviour
{
    public GameObject weaponHolder;
    public GameObject weapon;
    public GameObject weaponSheath;


    GameObject currentWeaponInHand;
    GameObject currentWeaponInSheath;
    // Start is called once before the first execution of Update after the MonoBehaviour is created
    void Start()
    {
        currentWeaponInHand = Instantiate(weapon, weaponHolder.transform);
    }

    public void DrawWeapon()
    {
        currentWeaponInHand = Instantiate(weapon, weaponHolder.transform);
        Destroy(currentWeaponInSheath);
    }

    public void SheathWeapon()
    {
        currentWeaponInHand = Instantiate(weapon, weaponSheath.transform);
        Destroy(currentWeaponInHand);
    }
}
