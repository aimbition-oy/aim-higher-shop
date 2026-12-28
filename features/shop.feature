Feature: Buying from the shop

  Rule: A parcel always has an address

    Scenario: Ordering with an address
      Given Anna has given her details
      When Anna orders a coat for 84.90
      Then Anna's order is placed

    Scenario: Ordering without an address
      Given Ben hasn't given his details
      When Ben orders a coat for 84.90
      Then Ben is told to give an address first

  Rule: Only the buyer sees an order

    Scenario: The buyer looks at her order
      Given Anna has ordered a coat for 84.90
      When Anna looks at that order
      Then Anna sees 84.90

    Scenario: Somebody else looks at it
      Given Anna has ordered a coat for 84.90
      When Ben looks at that order
      Then Ben is told there is no such order

  Rule: The warehouse sees an address only while the parcel is on its way

    Scenario: Packing the parcel
      Given Anna has ordered a coat for 84.90
      When the warehouse prints the label
      Then the label shows "Anna Virtanen" and "Kotikatu 1, Oulu"

    Scenario: After delivery
      Given Anna has ordered a coat for 84.90
      And the coat has been delivered
      When the warehouse prints the label
      Then the warehouse is refused

  Rule: You can take your data with you

    Scenario: Anna asks for her data
      Given Anna has ordered a coat for 84.90
      When Anna asks for her data
      Then Anna gets her name, her email, her address and 1 order

  Rule: Personal data stays out of the log

    Scenario: The log of an order
      Given Anna has ordered a coat for 84.90
      When the warehouse prints the label
      Then the log mentions that order
      And the log doesn't hold "Anna", "anna@example.com" or "Kotikatu"
